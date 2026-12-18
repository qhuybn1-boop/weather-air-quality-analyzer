import json
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
from threading import Event, Lock
from types import SimpleNamespace
from unittest.mock import Mock
from uuid import uuid4

import httpx
import pytest
from fastapi.testclient import TestClient

from src.api import app
from src.services import weather


FIXTURE_DIR = Path(__file__).parent / "fixtures"
AQ_LOCATIONS = ("api.openaq.org", "/v3/locations")
AQ_HOURS = ("api.openaq.org", "/v3/sensors/468/hours")
METEO_ARCHIVE = ("archive-api.open-meteo.com", "/v1/archive")


@pytest.fixture
def fixture_json():
    def load(name):
        return json.loads((FIXTURE_DIR / f"{name}.json").read_text(encoding="utf-8"))

    return load


@pytest.fixture(autouse=True)
def upstream(monkeypatch, tmp_path):
    routes = {}

    def dispatch(request):
        key = (request.url.host, request.url.path)
        if key not in routes:
            pytest.fail(f"Unexpected upstream request: {request.method} {request.url}")
        response = routes[key]
        return response(request) if callable(response) else httpx.Response(200, json=response)

    handler = Mock(side_effect=dispatch)
    transport = httpx.MockTransport(handler)
    client_class = httpx.Client

    def mock_client(**options):
        return client_class(transport=transport, **options)

    mock_http = SimpleNamespace(
        Client=mock_client,
        TimeoutException=httpx.TimeoutException,
        NetworkError=httpx.NetworkError,
        HTTPError=httpx.HTTPError,
    )
    monkeypatch.setattr(weather, "httpx", mock_http)
    monkeypatch.setattr(weather, "now", lambda: datetime(2026, 1, 15, 12, tzinfo=timezone.utc))
    monkeypatch.setattr(weather, "ROOT", tmp_path)
    monkeypatch.setenv("OPENAQ_API_KEY", "test-only-key")
    sleep = Mock()
    monkeypatch.setattr(weather, "time", SimpleNamespace(sleep=sleep))
    return SimpleNamespace(routes=routes, request=handler, sleep=sleep)


@pytest.fixture
def memory_db(monkeypatch, tmp_path):
    # A named shared :memory: database lets each production connection see the
    # same data across FastAPI worker threads. The anchor keeps it alive.
    uri = f"file:weather-test-{uuid4().hex}?mode=memory&cache=shared"

    def connect_memory(_path, **options):
        return sqlite3.connect(uri, uri=True, **options)

    monkeypatch.setattr(weather, "DB_PATH", tmp_path / "unused.db")
    monkeypatch.setattr(weather, "sqlite3", SimpleNamespace(connect=connect_memory, Row=sqlite3.Row))
    with closing(connect_memory(None)):
        yield


@pytest.fixture
def app_state(monkeypatch):
    monkeypatch.setattr(weather, "SCHEDULE_STOP", Event())
    monkeypatch.setattr(weather, "SCHEDULE_LOCK", Lock())
    monkeypatch.setattr(weather, "WRITE_LOCK", Lock())
    monkeypatch.setattr(weather, "SCHEDULE", dict.fromkeys(weather.SCHEDULE))
    # Schedule tests drive the scheduler explicitly, without waiting for a tick.
    monkeypatch.setattr(weather, "schedule_worker", lambda: None)


@pytest.fixture
def demo_client(memory_db, app_state, monkeypatch):
    monkeypatch.setattr(weather, "DEMO", True)
    with TestClient(app) as client:
        yield client


@pytest.fixture
def live_client(memory_db, app_state, monkeypatch, upstream, fixture_json):
    monkeypatch.setattr(weather, "DEMO", False)
    upstream.routes.update({
        AQ_LOCATIONS: fixture_json("openaq_locations"),
        AQ_HOURS: fixture_json("openaq_measurements"),
        METEO_ARCHIVE: fixture_json("openmeteo_hourly"),
    })
    with TestClient(app) as client:
        yield client


@pytest.fixture
def demo_request(demo_client):
    response = demo_client.get("/api/stations", params={"q": "Hà Nội"})
    assert response.status_code == 200
    station = response.json()["items"][0]
    return {"station_id": station["id"], "start_date": "2025-01-01", "end_date": "2025-01-02"}


@pytest.fixture
def live_request(live_client):
    imported = live_client.post("/api/catalog", json={"iso": "GB"}).raise_for_status().json()
    assert imported["imported"] == 1
    station = live_client.get("/api/stations").raise_for_status().json()["items"][0]
    return {"station_id": station["id"], "start_date": "2025-01-01", "end_date": "2025-01-01"}
