import pytest


def test_station_pages_are_disjoint_and_use_same_total(demo_client):
    pages = [demo_client.get("/api/stations", params={"page_size": 1, "page": page})
             .raise_for_status().json() for page in range(1, 5)]
    assert all(page["total"] == 3 for page in pages)
    assert [page["page"] for page in pages] == [1, 2, 3, 4]
    assert len({page["items"][0]["id"] for page in pages[:3]}) == 3
    assert pages[3]["items"] == []


@pytest.mark.parametrize(("params", "expected_id"), [
    ({"q": "tOkYo"}, -2),
    ({"q": "VN", "timezone_name": "Asia/Ho_Chi_Minh"}, -1),
    ({"timezone_name": "Europe/London"}, -3),
    ({"q": "Tokyo", "timezone_name": "Europe/London"}, None),
    ({"q": "not-a-station"}, None),
])
def test_station_search_and_timezone_filters(demo_client, params, expected_id):
    result = demo_client.get("/api/stations", params=params).raise_for_status().json()
    assert [station["openaq_location_id"] for station in result["items"]] == (
        [expected_id] if expected_id is not None else []
    )
    assert result["total"] == len(result["items"])


def test_catalog_import_chooses_lowest_pm25_sensor_and_deduplicates(live_client, upstream):
    for _ in range(2):
        result = live_client.post("/api/catalog", json={"iso": "GB", "page": 1}).raise_for_status().json()
        assert result["imported"] == 1
        assert result["skipped"] == 1
        assert result["has_more"] is False

    result = live_client.get("/api/stations", params={"q": "London"}).raise_for_status().json()
    assert result["total"] == 1
    station, = result["items"]
    assert station["openaq_location_id"] == 101
    assert station["sensor_id"] == 468
    assert station["timezone"] == "Europe/London"
    request = upstream.request.call_args.args[0]
    assert request.url.params["iso"] == "GB"
    assert request.url.params["page"] == "1"


@pytest.mark.parametrize("params", [{"page": 0}, {"page_size": 101}, {"start_date": "2025-01-01"}])
def test_station_request_validation(demo_client, params):
    assert demo_client.get("/api/stations", params=params).status_code == 422
