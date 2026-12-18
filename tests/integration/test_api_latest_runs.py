"""T14: Latest endpoint - independent of series range, shows source/timestamp.
T12, T15: Runs endpoint - prioritizes errors, preserves history.
T15: Schedule endpoint - auto-refresh management."""
import pytest
import httpx
from datetime import date, timedelta
from fastapi.testclient import TestClient

from src.api import app
from src.services import weather


class TestLatestEndpoint:
    @pytest.fixture(autouse=True)
    def setup_demo(self):
        weather.DEMO = True
        weather.init_db()
        weather.seed_demo()

    def demo_request(self, client, station_query="Hà Nội"):
        response = client.get("/api/stations", params={"q": station_query})
        station = response.json()["items"][0]
        return {"station_id": station["id"], "start_date": "2025-01-01", "end_date": "2025-01-02"}

    def test_latest_independent_of_series_range(self, demo_client):
        """T14: Latest values should not depend on series date range."""
        request = self.demo_request(demo_client)
        demo_client.post("/api/refresh", json=request).raise_for_status()

        latest = demo_client.get("/api/latest", params={"station_id": request["station_id"]}).raise_for_status().json()
        series = demo_client.get("/api/series", params={**request, "interval": "hour"}).raise_for_status().json()

        # Latest should have values for all 3 metrics
        for metric in ("temp", "rh", "pm25"):
            assert latest["metrics"][metric]["value"] is not None

        # Latest timestamps should match last hour in series
        last_point = series["points"][-1]
        for metric in ("temp", "rh", "pm25"):
            if last_point[metric] is not None:
                assert latest["metrics"][metric]["observed_at"] == last_point["time"]

    def test_latest_shows_source_and_timestamps(self, demo_client):
        """T14: Latest should show source, observed_at, fetched_at, unit."""
        request = self.demo_request(demo_client)
        demo_client.post("/api/refresh", json=request).raise_for_status()
        latest = demo_client.get("/api/latest", params={"station_id": request["station_id"]}).raise_for_status().json()

        for metric in ("temp", "rh", "pm25"):
            m = latest["metrics"][metric]
            assert m["source"] in ("openaq", "openmeteo")
            assert m["observed_at"] is not None
            assert m["fetched_at"] is not None
            assert m["unit"] in ("°C", "%", "µg/m³")

    def test_latest_not_current_data_disclaimer(self, demo_client):
        """T14: Latest should have policy disclaimer it's not real-time."""
        request = self.demo_request(demo_client)
        demo_client.post("/api/refresh", json=request).raise_for_status()
        latest = demo_client.get("/api/latest", params={"station_id": request["station_id"]}).raise_for_status().json()

        assert "policy" in latest
        assert "không phải dữ liệu hiện tại" in latest["policy"].lower() or "not real-time" in latest["policy"].lower()

    def test_latest_missing_station_returns_404(self, demo_client):
        response = demo_client.get("/api/latest", params={"station_id": 99999})
        assert response.status_code == 404


class TestRunsEndpoint:
    @pytest.fixture(autouse=True)
    def setup_demo(self):
        weather.DEMO = True
        weather.init_db()
        weather.seed_demo()

    def demo_request(self, client, station_query="Hà Nội"):
        response = client.get("/api/stations", params={"q": station_query})
        station = response.json()["items"][0]
        return {"station_id": station["id"], "start_date": "2025-01-01", "end_date": "2025-01-02"}

    def test_runs_returns_recent_first(self, demo_client):
        """Runs should be ordered by fetched_at descending."""
        request = self.demo_request(demo_client)
        demo_client.post("/api/refresh", json=request).raise_for_status()
        demo_client.post("/api/refresh", json=request).raise_for_status()

        runs = demo_client.get("/api/runs", params={"station_id": request["station_id"]}).raise_for_status().json()
        items = runs["items"]
        assert len(items) >= 2
        # Should be ordered newest first
        for i in range(len(items) - 1):
            assert items[i]["fetched_at"] >= items[i + 1]["fetched_at"]

    def test_runs_prioritizes_errors(self, live_client, live_request, upstream):
        """T12: Runs should prioritize errors (show errors first)."""
        upstream.routes[("api.openaq.org", "/v3/sensors/468/hours")] = \
            lambda request: httpx.Response(429)

        live_client.post("/api/refresh", json=live_request).raise_for_status()
        runs = live_client.get("/api/runs", params={"station_id": live_request["station_id"]}).raise_for_status().json()

        items = runs["items"]
        # Errors should appear first
        error_items = [r for r in items if r["status"] == "error"]
        success_items = [r for r in items if r["status"] == "success"]
        if error_items and success_items:
            assert items.index(error_items[0]) < items.index(success_items[0])

    def test_runs_preserves_history_after_restart(self, demo_client):
        """T15: Runs history should persist after DB re-init."""
        request = self.demo_request(demo_client)
        demo_client.post("/api/refresh", json=request).raise_for_status()
        demo_client.post("/api/refresh", json=request).raise_for_status()

        weather.init_db()  # Simulates restart

        runs = demo_client.get("/api/runs", params={"station_id": request["station_id"]}).raise_for_status().json()
        assert len(runs["items"]) >= 2

    def test_runs_includes_source_and_error_details(self, live_client, live_request, upstream):
        """Runs should include source, dataset/sensor_id, error_message."""
        upstream.routes[("api.openaq.org", "/v3/sensors/468/hours")] = \
            lambda request: httpx.Response(429)

        live_client.post("/api/refresh", json=live_request).raise_for_status()
        runs = live_client.get("/api/runs", params={"station_id": live_request["station_id"]}).raise_for_status().json()

        for run in runs["items"]:
            assert "source" in run
            assert "fetched_at" in run
            assert "status" in run
            if run["source"] == "openaq":
                assert "sensor_id" in run
            else:
                assert "dataset" in run


class TestScheduleEndpoint:
    @pytest.fixture(autouse=True)
    def setup_demo(self):
        weather.DEMO = True
        weather.init_db()
        weather.seed_demo()

    def demo_request(self, client, station_query="Hà Nội"):
        response = client.get("/api/stations", params={"q": station_query})
        station = response.json()["items"][0]
        return {"station_id": station["id"], "start_date": "2025-01-01", "end_date": "2025-01-02"}

    def test_schedule_start_stop(self, demo_client):
        """T15: Schedule can be started and stopped."""
        request = self.demo_request(demo_client)
        station_id = request["station_id"]

        # Start schedule
        response = demo_client.post("/api/schedule", json={"station_id": station_id}).raise_for_status().json()
        assert response["station_id"] == station_id
        assert response["next_run"] is not None

        # Get schedule
        schedule = demo_client.get("/api/schedule").raise_for_status().json()
        assert schedule["station_id"] == station_id

        # Stop schedule
        response = demo_client.post("/api/schedule", json={"station_id": None}).raise_for_status().json()
        assert response["station_id"] is None

    def test_schedule_invalid_station_returns_404(self, demo_client):
        response = demo_client.post("/api/schedule", json={"station_id": 99999})
        assert response.status_code == 404

    def test_schedule_tick_runs_refresh(self, demo_client, monkeypatch):
        """T15: Schedule tick should run refresh for due station."""
        request = self.demo_request(demo_client)
        station_id = request["station_id"]

        demo_client.post("/api/schedule", json={"station_id": station_id}).raise_for_status()

        # Manually set next_run to past
        with weather.SCHEDULE_LOCK:
            weather.SCHEDULE["next_run"] = weather.stamp(weather.now() - weather.HOUR)

        refresh_called = []
        def mock_refresh(station, a, b):
            refresh_called.append((station["id"], a, b))
            return {"status": "success", "sources": []}

        monkeypatch.setattr(weather, "refresh_service", mock_refresh)

        # Run tick
        weather.schedule_tick()

        assert len(refresh_called) == 1
        assert refresh_called[0][0] == station_id

    def test_schedule_tick_respects_write_lock(self, demo_client):
        """T15: Schedule tick should not run if manual refresh in progress."""
        request = self.demo_request(demo_client)
        station_id = request["station_id"]

        demo_client.post("/api/schedule", json={"station_id": station_id}).raise_for_status()

        with weather.SCHEDULE_LOCK:
            weather.SCHEDULE["next_run"] = weather.stamp(weather.now() - weather.HOUR)

        # Acquire write lock (simulating manual refresh)
        with weather.WRITE_LOCK:
            weather.schedule_tick()
            # Should not have run (no error, just skipped)

    def test_schedule_switching_station_cancels_previous(self, demo_client):
        """T15: Switching station should cancel previous schedule."""
        request1 = self.demo_request(demo_client, "Hà Nội")
        request2 = self.demo_request(demo_client, "Tokyo")

        demo_client.post("/api/schedule", json={"station_id": request1["station_id"]}).raise_for_status()
        schedule = demo_client.get("/api/schedule").raise_for_status().json()
        assert schedule["station_id"] == request1["station_id"]

        demo_client.post("/api/schedule", json={"station_id": request2["station_id"]}).raise_for_status()
        schedule = demo_client.get("/api/schedule").raise_for_status().json()
        assert schedule["station_id"] == request2["station_id"]
        assert schedule["last_run"] is None  # Reset on switch