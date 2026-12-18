from datetime import timedelta
from unittest.mock import Mock, call

import httpx
import pytest

from src.services import weather


AQ_HOURS = ("api.openaq.org", "/v3/sensors/468/hours")
METEO_ARCHIVE = ("archive-api.open-meteo.com", "/v1/archive")


def test_health_dashboard_assets_and_private_files(demo_client):
    home = demo_client.get("/").raise_for_status()
    assert "/assets/dashboard.css" in home.text
    assert "/assets/main.js" in home.text
    for url, media_type in (
        ("/assets/dashboard.css", "text/css"),
        ("/assets/main.js", "text/javascript"),
        ("/assets/city-at-dusk.jpg", "image/jpeg"),
    ):
        asset = demo_client.get(url).raise_for_status()
        assert asset.headers["content-type"].startswith(media_type)
        assert asset.content
    assert "function drawChart(" in demo_client.get("/assets/main.js").text
    assert demo_client.get("/api/health").raise_for_status().json()["mode"] == "demo"
    assert demo_client.get("/.env").status_code == 404
    assert demo_client.get("/assets/services/weather.py").status_code == 404


def test_sync_validates_dates_interval_origin_and_station(demo_client, demo_request):
    assert demo_client.get("/series", params={**demo_request, "interval": "bad"}).status_code == 422
    assert demo_client.post("/refresh", json={**demo_request, "end_date": "2024-01-01"}).status_code == 422
    forbidden = demo_client.post("/refresh", json=demo_request, headers={"Origin": "https://example.test"})
    assert forbidden.status_code == 403
    assert demo_client.get("/api/latest", params={"station_id": 9999}).status_code == 404


def test_live_sync_joins_mock_responses_and_records_provenance(live_client, live_request, upstream):
    refresh = live_client.post("/api/refresh", json=live_request).raise_for_status().json()
    assert refresh["status"] == "success"
    series = live_client.get("/api/series", params=live_request).raise_for_status().json()
    assert series["points"][0] == {"time": "2025-01-01T00:00:00Z", "pm25": 12.5, "rh": 72, "temp": -1}
    assert series["points"][1] == {"time": "2025-01-01T01:00:00Z", "pm25": None, "rh": None, "temp": 3}
    assert series["coverage_state"] == "incomplete"
    station_id = live_request["station_id"]
    latest = live_client.get("/api/latest", params={"station_id": station_id}).raise_for_status().json()["metrics"]
    assert (latest["pm25"]["source"], latest["pm25"]["sensor_id"]) == ("openaq", 468)
    assert (latest["temp"]["source"], latest["temp"]["dataset"]) == ("openmeteo", "archive")
    requests = [entry.args[0] for entry in upstream.request.call_args_list]
    aq_request, weather_request = requests[-2:]
    assert aq_request.headers["X-API-Key"] == "test-only-key"
    assert "X-API-Key" not in weather_request.headers
    assert weather_request.url.params["timezone"] == "UTC"


def test_rate_limit_is_reported_and_other_source_can_succeed(live_client, live_request, upstream):
    upstream.routes[AQ_HOURS] = lambda request: httpx.Response(429)
    upstream.request.reset_mock()
    response = live_client.post("/api/refresh", json=live_request).raise_for_status()
    result = response.json()
    assert result["status"] == "partial"
    sources = {entry["source"]: entry for entry in result["sources"]}
    assert sources["openaq"]["status"] == "error"
    assert "429" in sources["openaq"]["errors"][0]
    assert sources["openmeteo"]["status"] == "success"
    assert upstream.request.call_count == 2  # One request per source, no retry on 429.
    assert "test-only-key" not in response.text
    series = live_client.get("/api/series", params=live_request).raise_for_status().json()
    assert series["coverage_state"] == "unknown"
    assert series["statistics"]["temp"]["valid_count"] == 2


def test_timeout_retries_then_preserves_previously_saved_values(live_client, live_request, upstream):
    saved = live_client.post("/api/refresh", json=live_request).raise_for_status().json()
    assert saved["status"] == "success"
    previous = live_client.get("/api/series", params=live_request).raise_for_status().json()

    def timeout(request):
        raise httpx.ReadTimeout("simulated timeout", request=request)

    upstream.routes[AQ_HOURS] = timeout
    upstream.routes[METEO_ARCHIVE] = timeout
    upstream.request.reset_mock()
    refresh = live_client.post("/api/refresh", json=live_request).raise_for_status().json()
    assert refresh["status"] == "error"
    assert all("dữ liệu cũ được giữ" in source["errors"][0] for source in refresh["sources"])
    assert upstream.request.call_count == 6
    assert upstream.sleep.call_args_list == [call(2), call(5), call(2), call(5)]
    current = live_client.get("/api/series", params=live_request).raise_for_status().json()
    assert current["points"] == previous["points"]
    assert current["statistics"] == previous["statistics"]


def test_empty_sources_are_different_from_not_yet_loaded(live_client, live_request, upstream):
    series = live_client.get("/api/series", params=live_request).raise_for_status().json()
    assert series["coverage_state"] == "unknown"
    upstream.routes[AQ_HOURS] = {"results": []}
    upstream.routes[METEO_ARCHIVE] = {
        "hourly_units": {"temperature_2m": "°C", "relative_humidity_2m": "%"},
        "hourly": {"time": [], "temperature_2m": [], "relative_humidity_2m": []},
    }
    result = live_client.post("/api/refresh", json=live_request).raise_for_status().json()
    assert result["status"] == "success"
    series = live_client.get("/api/series", params=live_request).raise_for_status().json()
    assert series["coverage_state"] == "missing_metric"
    assert series["statistics"]["pm25"]["avg"] is None


def measurement_item(hour):
    return {
        "parameter": {"name": "pm25", "units": "µg/m³"},
        "period": {
            "datetimeFrom": {"utc": weather.stamp(hour)},
            "datetimeTo": {"utc": weather.stamp(hour + weather.HOUR)},
        },
        "value": 10,
    }


def test_openaq_requests_the_next_page(upstream):
    start = weather.parse_time("2025-01-01T00:00:00Z")
    first = [measurement_item(start + i * weather.HOUR) for i in range(1000)]
    pages = {"1": first, "2": [measurement_item(start + 1000 * weather.HOUR)]}
    upstream.routes[AQ_HOURS] = lambda request: httpx.Response(200, json={"results": pages[request.url.params["page"]]})
    rows = weather.aq_hours({"sensor_id": 468}, start, start + timedelta(days=50))
    assert len(rows) == 1001
    assert [entry.args[0].url.params["page"] for entry in upstream.request.call_args_list] == ["1", "2"]


@pytest.mark.parametrize("second_page", ["repeat", "rate_limit"])
def test_failed_openaq_pagination_is_not_committed(live_client, live_request, upstream, second_page):
    start = weather.parse_time("2025-01-01T00:00:00Z")
    page = [measurement_item(start + i * weather.HOUR) for i in range(1000)]

    def reply(request):
        if second_page == "rate_limit" and request.url.params["page"] == "2":
            return httpx.Response(429)
        return httpx.Response(200, json={"results": page})

    upstream.routes[AQ_HOURS] = reply
    result = live_client.post("/api/refresh", json=live_request).raise_for_status().json()
    assert result["status"] == "partial"
    series = live_client.get("/api/series", params=live_request).raise_for_status().json()
    assert series["coverage_state"] == "unknown"
    assert series["fetched"]["openaq"] is False
    assert series["statistics"]["pm25"]["valid_count"] == 0
    runs = live_client.get("/api/runs", params={"station_id": live_request["station_id"]})
    aq_runs = [run for run in runs.raise_for_status().json()["items"] if run["source"] == "openaq"]
    assert [run["status"] for run in aq_runs] == ["error"]


def test_manual_sync_conflict_and_hourly_schedule(demo_client, demo_request, monkeypatch):
    station_id = demo_request["station_id"]
    schedule = demo_client.post("/api/schedule", json={"station_id": station_id}).raise_for_status().json()
    assert schedule["station_id"] == station_id
    with weather.SCHEDULE_LOCK:
        weather.SCHEDULE["next_run"] = weather.stamp(weather.now() - weather.HOUR)

    refresh = Mock(return_value={"status": "success"})
    monkeypatch.setattr(weather, "refresh_service", refresh)
    with weather.WRITE_LOCK:
        assert demo_client.post("/api/refresh", json=demo_request).status_code == 409
        weather.schedule_tick()
        refresh.assert_not_called()

    weather.schedule_tick()
    refresh.assert_called_once()
    schedule = demo_client.get("/api/schedule").raise_for_status().json()
    assert schedule["last_status"] == "success"
    assert weather.parse_time(schedule["next_run"]) > weather.now()
    assert demo_client.post("/api/schedule", json={"station_id": None}).raise_for_status().json()["station_id"] is None
    assert demo_client.post("/api/schedule", json={"station_id": 99999}).status_code == 404
