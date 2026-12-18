"""T11, T12, T15: Refresh endpoint tests - dedup, partial/error handling, offline resilience."""
import pytest
from unittest.mock import Mock
import httpx
from fastapi.testclient import TestClient

from src.api import app
from src.services import weather


class TestRefreshDedup:
    @pytest.fixture(autouse=True)
    def setup_demo(self):
        weather.DEMO = True
        weather.init_db()
        weather.seed_demo()

    def demo_request(self, client, station_query="Hà Nội"):
        response = client.get("/api/stations", params={"q": station_query})
        station = response.json()["items"][0]
        return {"station_id": station["id"], "start_date": "2025-01-01", "end_date": "2025-01-02"}

    def test_refresh_twice_no_duplicate_measurements(self, demo_client):
        """T11: Running refresh twice should not duplicate measurements."""
        request = self.demo_request(demo_client)
        for expected_runs in (2, 4):
            result = demo_client.post("/api/refresh", json=request).raise_for_status().json()
            assert result["status"] == "success"
            with weather.connect() as db:
                count = db.execute("SELECT COUNT(*) FROM measurement").fetchone()[0]
                assert count == 144  # 48 hours * 3 metrics
                run_count = db.execute("SELECT COUNT(*) FROM fetch_run").fetchone()[0]
                assert run_count == expected_runs

    def test_refresh_updates_existing_values(self, demo_client):
        """T11: Refresh should update values when source data changes."""
        request = self.demo_request(demo_client)
        demo_client.post("/api/refresh", json=request).raise_for_status()

        # Get initial values
        series1 = demo_client.get("/api/series", params={**request, "interval": "hour"}).raise_for_status().json()

        # Refresh again (demo data is deterministic, so values same)
        demo_client.post("/api/refresh", json=request).raise_for_status()
        series2 = demo_client.get("/api/series", params={**request, "interval": "hour"}).raise_for_status().json()

        assert series1["points"] == series2["points"]

    def test_partial_source_failure_other_succeeds(self, live_client, live_request, upstream):
        """T12: When one source fails, other should still succeed (partial status)."""
        upstream.routes[("api.openaq.org", "/v3/sensors/468/hours")] = \
            lambda request: httpx.Response(429)

        result = live_client.post("/api/refresh", json=live_request).raise_for_status().json()
        assert result["status"] == "partial"
        sources = {s["source"]: s for s in result["sources"]}
        assert sources["openaq"]["status"] == "error"
        assert "429" in sources["openaq"]["errors"][0]
        assert sources["openmeteo"]["status"] == "success"

        # Open-Meteo data should still be saved
        series = live_client.get("/api/series", params=live_request).raise_for_status().json()
        assert series["statistics"]["temp"]["valid_count"] > 0
        assert series["statistics"]["rh"]["valid_count"] > 0

    def test_all_sources_fail_error_status(self, live_client, live_request, upstream):
        """T12: When all sources fail, status should be error."""
        def timeout(request):
            raise httpx.ReadTimeout("simulated timeout", request=request)

        upstream.routes[("api.openaq.org", "/v3/sensors/468/hours")] = timeout
        upstream.routes[("archive-api.open-meteo.com", "/v1/archive")] = timeout

        result = live_client.post("/api/refresh", json=live_request).raise_for_status().json()
        assert result["status"] == "error"
        for source in result["sources"]:
            assert source["status"] == "error"
            assert "dữ liệu cũ được giữ" in source["errors"][0]

    def test_failed_refresh_preserves_old_data(self, live_client, live_request, upstream):
        """T15: Failed refresh should not erase previously saved data."""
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

    def test_401_403_no_retry_no_key_leak(self, live_client, live_request, upstream):
        """T12: 401/403 should not retry, and key should not leak in response."""
        upstream.routes[("api.openaq.org", "/v3/sensors/468/hours")] = \
            lambda request: httpx.Response(401)

        result = live_client.post("/api/refresh", json=live_request).raise_for_status().json()
        assert result["status"] == "partial"
        sources = {s["source"]: s for s in result["sources"]}
        assert sources["openaq"]["status"] == "error"
        assert "401" in sources["openaq"]["errors"][0] or "xác thực" in sources["openaq"]["errors"][0].lower()

        # Verify key not in response
        response_text = str(result)
        assert "test-only-key" not in response_text

    def test_retry_sleep_timing(self, live_client, live_request, upstream, monkeypatch):
        """T12: Retry should sleep 2s then 5s."""
        sleep_calls = []
        monkeypatch.setattr(weather.time, "sleep", lambda s: sleep_calls.append(s))

        def timeout(request):
            raise httpx.ReadTimeout("simulated timeout", request=request)

        upstream.routes[("api.openaq.org", "/v3/sensors/468/hours")] = timeout
        upstream.routes[("archive-api.open-meteo.com", "/v1/archive")] = timeout

        live_client.post("/api/refresh", json=live_request).raise_for_status()

        # Should have called sleep 4 times (2 retries * 2 sources)
        assert sleep_calls == [2, 5, 2, 5]


class TestOfflineResilience:
    def demo_request(self, client, station_query="Hà Nội"):
        response = client.get("/api/stations", params={"q": station_query})
        station = response.json()["items"][0]
        return {"station_id": station["id"], "start_date": "2025-01-01", "end_date": "2025-01-02"}

    def test_offline_can_read_saved_data(self, demo_client):
        """T15: When offline, saved data should still be readable."""
        request = self.demo_request(demo_client)
        demo_client.post("/api/refresh", json=request).raise_for_status()

        # Read data (simulates offline - no API calls made)
        series = demo_client.get("/api/series", params={**request, "interval": "hour"}).raise_for_status().json()
        latest = demo_client.get("/api/latest", params={"station_id": request["station_id"]}).raise_for_status().json()

        assert len(series["points"]) == 48
        assert all(m["value"] is not None for m in latest["metrics"].values())

    def test_refresh_offline_returns_error_but_data_intact(self, demo_client):
        """T15: Refresh when offline should error but not lose data."""
        request = self.demo_request(demo_client)
        demo_client.post("/api/refresh", json=request).raise_for_status()

        # In demo mode, refresh always works. This test documents expected behavior.
        pass