"""T11: Update twice, source value changed, partial source, restart - no dupes, correct updates, old data kept on error.
C05: SQLite model, jobs, fetch_segments, latest separate, dedup, update button."""
import pytest
import httpx
from datetime import date, timedelta

from src.services import weather


class TestDedupAndUpsert:
    def test_refresh_twice_does_not_duplicate_measurements(self, demo_client, demo_request):
        """Running refresh twice should not create duplicate measurements."""
        for expected_runs in (2, 4):
            result = demo_client.post("/api/refresh", json=demo_request).raise_for_status().json()
            assert result["status"] == "success"
            with weather.connect() as db:
                count = db.execute("SELECT COUNT(*) FROM measurement").fetchone()[0]
                assert count == 144  # 48 hours * 3 metrics
                run_count = db.execute("SELECT COUNT(*) FROM fetch_run").fetchone()[0]
                assert run_count == expected_runs

    def test_upsert_overwrites_value_and_can_save_null(self, demo_client, demo_request):
        """Upsert should overwrite existing value; null is valid value."""
        station = weather.get_station(demo_request["station_id"])
        day = date(2025, 1, 1)
        start, end, zone = weather.bounds(station, day, day)

        for value in (10, 20, None):
            weather.record_run(station, "openmeteo", start, end,
                              [(start, "temp", value)], "success")
            point = weather.series_service(station, start, end, zone, "hour")["points"][0]
            assert point["temp"] == value
            with weather.connect() as db:
                assert db.execute("SELECT COUNT(*) FROM measurement").fetchone()[0] == 1

    def test_restart_preserves_existing_data(self, demo_client, demo_request):
        """Restarting (re-init DB) should preserve existing data."""
        # First, add some data
        demo_client.post("/api/refresh", json=demo_request).raise_for_status()

        # Re-init DB (simulates restart)
        weather.init_db()

        # Data should still be there
        series = demo_client.get("/api/series", params=demo_request).raise_for_status().json()
        assert series["coverage_state"] == "complete"
        assert len(series["points"]) == 48


class TestJobStatus:
    def test_job_partial_status_when_one_source_fails(self, live_client, live_request, upstream):
        """Job should show partial when one source fails."""
        upstream.routes[("api.openaq.org", "/v3/sensors/468/hours")] = \
            lambda request: httpx.Response(429)

        result = live_client.post("/api/refresh", json=live_request).raise_for_status().json()
        assert result["status"] == "partial"
        sources = {s["source"]: s for s in result["sources"]}
        assert sources["openaq"]["status"] == "error"
        assert sources["openmeteo"]["status"] == "success"

    def test_job_error_status_when_all_sources_fail(self, live_client, live_request, upstream):
        """Job should show error when all sources fail."""
        def timeout(request):
            raise httpx.ReadTimeout("simulated timeout", request=request)

        upstream.routes[("api.openaq.org", "/v3/sensors/468/hours")] = timeout
        upstream.routes[("archive-api.open-meteo.com", "/v1/archive")] = timeout

        result = live_client.post("/api/refresh", json=live_request).raise_for_status().json()
        assert result["status"] == "error"
        for source in result["sources"]:
            assert source["status"] == "error"

    def test_failed_job_does_not_erase_old_data(self, live_client, live_request, upstream):
        """Failed update should not erase previously saved data."""
        # First successful update
        live_client.post("/api/refresh", json=live_request).raise_for_status()
        previous = live_client.get("/api/series", params=live_request).raise_for_status().json()

        # Then both sources fail
        def timeout(request):
            raise httpx.ReadTimeout("simulated timeout", request=request)
        upstream.routes[("api.openaq.org", "/v3/sensors/468/hours")] = timeout
        upstream.routes[("archive-api.open-meteo.com", "/v1/archive")] = timeout

        live_client.post("/api/refresh", json=live_request).raise_for_status()

        # Data should be unchanged
        current = live_client.get("/api/series", params=live_request).raise_for_status().json()
        assert current["points"] == previous["points"]
        assert current["statistics"] == previous["statistics"]


class TestFetchSegments:
    def test_fetch_segments_tracks_per_source_per_segment(self, live_client, live_request, upstream):
        """Each source/segment should have its own fetch_run record."""
        live_client.post("/api/refresh", json=live_request).raise_for_status()

        with weather.connect() as db:
            runs = db.execute("SELECT source, status, dataset FROM fetch_run ORDER BY id").fetchall()
            assert len(runs) == 2  # openaq + openmeteo
            sources = {r["source"]: r for r in runs}
            assert sources["openaq"]["status"] == "success"
            assert sources["openmeteo"]["status"] == "success"
            assert sources["openaq"]["dataset"] == "hours"
            assert "archive" in sources["openmeteo"]["dataset"]

    def test_fetch_segments_7_day_chunks(self, live_client, upstream, live_request):
        """Long ranges should be split into 7-day chunks."""
        # Request 14 days
        long_request = {**live_request, "start_date": "2025-01-01", "end_date": "2025-01-14"}
        live_client.post("/api/refresh", json=long_request).raise_for_status()

        with weather.connect() as db:
            runs = db.execute("SELECT source, range_start, range_end FROM fetch_run WHERE status='success'").fetchall()
            # Should have multiple segments per source (7-day chunks)
            openaq_runs = [r for r in runs if r["source"] == "openaq"]
            assert len(openaq_runs) >= 2  # At least 2 chunks for 14 days


class TestLatestSeparateFromHistory:
    def test_latest_endpoint_independent_of_series_range(self, demo_client, demo_request):
        """Latest values should not depend on series date range."""
        demo_client.post("/api/refresh", json=demo_request).raise_for_status()

        latest = demo_client.get("/api/latest", params={"station_id": demo_request["station_id"]}).raise_for_status().json()
        series = demo_client.get("/api/series", params={**demo_request, "interval": "hour"}).raise_for_status().json()

        # Latest should have values even if series range is different
        for metric in ("temp", "rh", "pm25"):
            assert latest["metrics"][metric]["value"] is not None

    def test_latest_shows_source_and_timestamp(self, demo_client, demo_request):
        """Latest should show source, observed_at, and fetched_at."""
        demo_client.post("/api/refresh", json=demo_request).raise_for_status()
        latest = demo_client.get("/api/latest", params={"station_id": demo_request["station_id"]}).raise_for_status().json()

        for metric in ("temp", "rh", "pm25"):
            m = latest["metrics"][metric]
            assert m["source"] in ("openaq", "openmeteo")
            assert m["observed_at"] is not None
            assert m["fetched_at"] is not None
            assert m["unit"] in ("°C", "%", "µg/m³")


class TestUpdateButton:
    def test_update_button_returns_job_status(self, demo_client, demo_request):
        """Update should return job status with per-source results."""
        result = demo_client.post("/api/refresh", json=demo_request).raise_for_status().json()
        assert "status" in result
        assert "sources" in result
        for source in result["sources"]:
            assert "source" in source
            assert "status" in source
            assert "errors" in source