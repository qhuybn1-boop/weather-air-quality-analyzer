from datetime import datetime, timedelta, timezone

from src.services import weather


UTC = timezone.utc


def test_merge_pm25_fills_only_missing_hours(monkeypatch):
    start = datetime(2026, 1, 1, tzinfo=UTC)
    end = start + timedelta(hours=3)
    station = {"latitude": 21.0278, "longitude": 105.8342}

    monkeypatch.setattr(weather, "openmeteo_pm25_hours", lambda s, a, b: [
        (start, "pm25", 12.0),
        (start + timedelta(hours=1), "pm25", 13.0),
        (start + timedelta(hours=2), "pm25", 14.0),
    ])

    rows, fallback_count = weather.merge_pm25_fallback(
        station, start, end,
        [(start, "pm25", 20.0)],
    )

    assert len(rows) == 3
    assert rows[0][2] == 20.0
    assert rows[1][2] == 13.0
    assert rows[2][2] == 14.0
    assert fallback_count == 2


def test_openmeteo_pm25_function_marks_invalid_payload(monkeypatch):
    station = {"latitude": 21.0278, "longitude": 105.8342}
    start = datetime(2026, 1, 1, tzinfo=UTC)
    end = start + timedelta(hours=1)

    monkeypatch.setattr(weather, "request_json", lambda *args, **kwargs: {
        "hourly": {"time": ["2026-01-01T00:00"], "pm2_5": [20.0]},
        "hourly_units": {"pm2_5": "invalid-unit"},
    })

    try:
        weather.openmeteo_pm25_hours(station, start, end)
        assert False, "Invalid PM2.5 unit must raise SourceError"
    except weather.SourceError:
        pass
