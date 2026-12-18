from datetime import date

import pytest

from src.services import weather


def measurement_count():
    with weather.connect() as db:
        return db.execute("SELECT COUNT(*) FROM measurement").fetchone()[0]


def test_refresh_twice_does_not_duplicate_measurements(demo_client, demo_request):
    for expected_runs in (2, 4):
        result = demo_client.post("/refresh", json=demo_request).raise_for_status().json()
        assert result["status"] == "success"
        assert measurement_count() == 144
        with weather.connect() as db:
            assert db.execute("SELECT COUNT(*) FROM fetch_run").fetchone()[0] == expected_runs

    weather.init_db()
    assert measurement_count() == 144
    series = demo_client.get("/series", params=demo_request).raise_for_status().json()
    assert series["coverage_state"] == "complete"
    assert len(series["points"]) == 48


def test_upsert_overwrites_value_and_can_save_null(demo_client, demo_request):
    station = weather.get_station(demo_request["station_id"])
    day = date(2025, 1, 1)
    start, end, zone = weather.bounds(station, day, day)
    for value in (10, 20, None):
        weather.record_run(station, "openmeteo", start, end, [(start, "temp", value)], "success")
        point = weather.series_service(station, start, end, zone, "hour")["points"][0]
        assert point["temp"] == value
        assert measurement_count() == 1


@pytest.mark.parametrize(("query", "coverage"), [
    ("Hà Nội", "complete"), ("Tokyo", "incomplete"), ("London", "missing_metric"),
])
def test_demo_quality_before_and_after_sync(demo_client, demo_request, query, coverage):
    station = demo_client.get("/api/stations", params={"q": query}).raise_for_status().json()["items"][0]
    params = {**demo_request, "station_id": station["id"], "interval": "day"}
    series = demo_client.get("/api/series", params=params).raise_for_status().json()
    assert series["coverage_state"] == "unknown"
    demo_client.post("/api/refresh", json={**demo_request, "station_id": station["id"]}).raise_for_status()
    series = demo_client.get("/api/series", params=params).raise_for_status().json()
    assert series["coverage_state"] == coverage
    assert len(series["points"]) == 2
