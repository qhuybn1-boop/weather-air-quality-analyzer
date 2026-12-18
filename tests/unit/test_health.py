"""T01: Health, startup, and configuration tests."""
import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from src.api import app
from src.services import weather

# Project root (not affected by monkeypatch in fixtures)
PROJECT_ROOT = Path(__file__).resolve().parents[2]


class TestHealthAndConfig:
    def test_health_endpoint_returns_ok(self):
        with TestClient(app) as client:
            response = client.get("/api/health")
            assert response.status_code == 200
            data = response.json()
            assert data["status"] == "ok"
            assert data["mode"] in ("demo", "live")
            assert "today_utc" in data
            assert "latest_policy" in data

    def test_health_does_not_leak_secret(self):
        """Ensure API key is never exposed in health response."""
        with TestClient(app) as client:
            response = client.get("/api/health")
            assert response.status_code == 200
            text = response.text
            assert "OPENAQ_API_KEY" not in text
            assert "test-only-key" not in text

    def test_missing_env_key_shows_clear_error_not_crash(self, monkeypatch):
        """Missing API key should give clear error, not crash."""
        monkeypatch.delenv("OPENAQ_API_KEY", raising=False)
        weather.DEMO = False

        with TestClient(app) as client:
            # Catalog endpoint should return clear error about missing key
            response = client.post("/api/catalog", json={"iso": "VN", "page": 1})
            assert response.status_code == 502
            assert "Thiếu OPENAQ_API_KEY" in response.json()["error"]

    def test_invalid_iana_zone_returns_409(self):
        """Invalid timezone should return 409 with clear message."""
        from fastapi import HTTPException
        with pytest.raises(HTTPException) as exc:
            weather.bounds({"timezone": "Invalid/Zone"},
                          weather.parse_time("2025-01-01T00:00:00Z").date(),
                          weather.parse_time("2025-01-01T00:00:00Z").date())
        assert exc.value.status_code == 409
        assert "IANA" in exc.value.detail

    def test_future_date_range_returns_422(self):
        """Future date range should return 422."""
        from fastapi import HTTPException
        future = weather.now().date() + weather.timedelta(days=10)
        with pytest.raises(HTTPException) as exc:
            weather.bounds({"timezone": "UTC"}, future, future)
        assert exc.value.status_code == 422
        assert "tương lai" in exc.value.detail

    def test_date_range_too_long_returns_422(self):
        """Date range > 366 days should return 422."""
        from fastapi import HTTPException
        start = weather.now().date() - weather.timedelta(days=400)
        end = weather.now().date()
        with pytest.raises(HTTPException) as exc:
            weather.bounds({"timezone": "UTC"}, start, end)
        assert exc.value.status_code == 422
        assert "366" in exc.value.detail

    def test_start_after_end_returns_422(self):
        """Start date after end date should return 422."""
        from fastapi import HTTPException
        with pytest.raises(HTTPException) as exc:
            weather.bounds({"timezone": "UTC"},
                          weather.now().date(),
                          weather.now().date() - weather.timedelta(days=1))
        assert exc.value.status_code == 422
        assert "sai" in exc.value.detail


class TestAppStartup:
    def test_app_starts_without_errors(self):
        """App should start and serve health endpoint."""
        with TestClient(app) as client:
            response = client.get("/api/health")
            assert response.status_code == 200

    def test_demo_mode_works(self):
        """Demo mode should work without API key."""
        weather.DEMO = True
        with TestClient(app) as client:
            response = client.get("/api/health")
            assert response.status_code == 200
            assert response.json()["mode"] == "demo"


class TestConfigFiles:
    def test_env_example_exists(self):
        """Should have .env.example file."""
        assert Path(PROJECT_ROOT / ".env.example").exists()

    def test_gitignore_exists(self):
        """Should have .gitignore file."""
        assert Path(PROJECT_ROOT / ".gitignore").exists()

    def test_env_example_has_key_placeholder(self):
        """.env.example should have OPENAQ_API_KEY placeholder."""
        content = (Path(PROJECT_ROOT / ".env.example")).read_text()
        assert "OPENAQ_API_KEY" in content