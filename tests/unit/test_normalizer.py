from datetime import date, timedelta

import pytest
from fastapi import HTTPException

from src.services import weather


def test_merge_sources_on_utc_hour(fixture_json, monkeypatch):
    station = {"latitude": 51.5, "longitude": -0.1}
    start = weather.parse_time("2025-01-01T00:00:00Z")
    end = start + 3 * weather.HOUR
    data = fixture_json("openmeteo_hourly")
    monkeypatch.setattr(weather, "request_json", lambda url, params: data)

    aq = weather.parse_aq(fixture_json("openaq_measurements")["results"])
    meteo, dataset = weather.weather_hours(station, start, end)
    observations = [(weather.stamp(hour), metric, value) for hour, metric, value in aq + meteo]

    assert dataset == "archive"
    assert weather.hourly_points(start, end, observations) == [
        {"time": "2025-01-01T00:00:00Z", "pm25": 12.5, "temp": -1.0, "rh": 72.0},
        {"time": "2025-01-01T01:00:00Z", "pm25": None, "temp": 3.0, "rh": None},
        {"time": "2025-01-01T02:00:00Z", "pm25": None, "temp": None, "rh": None},
    ]


def test_pm25_rejects_unaligned_hour(fixture_json):
    item = fixture_json("openaq_measurements")["results"][0]
    item["period"]["datetimeFrom"]["utc"] = "2025-01-01T00:30:00Z"
    item["period"]["datetimeTo"]["utc"] = "2025-01-01T01:30:00Z"
    with pytest.raises(weather.SourceError, match="lệch giờ UTC"):
        weather.parse_aq([item])


def test_pm25_rejects_unsupported_unit(fixture_json):
    item = fixture_json("openaq_measurements")["results"][0]
    item["parameter"]["units"] = "mg/m³"
    with pytest.raises(weather.SourceError, match="đơn vị"):
        weather.parse_aq([item])


def test_weather_rejects_unsupported_unit(fixture_json, monkeypatch):
    data = fixture_json("openmeteo_hourly")
    data["hourly_units"]["temperature_2m"] = "°F"
    monkeypatch.setattr(weather, "request_json", lambda url, params: data)
    start = weather.parse_time("2025-01-01T00:00:00Z")
    with pytest.raises(weather.SourceError, match="đơn vị"):
        weather.weather_hours({"latitude": 51.5, "longitude": -0.1}, start, start + weather.HOUR)


@pytest.mark.parametrize(("metric", "value", "expected"), [
    ("temp", -1, -1.0),
    ("pm25", -1, None),
    ("pm25", 0, 0.0),
    ("rh", 105, None),
    ("rh", 100, 100.0),
    ("temp", float("nan"), None),
    ("temp", True, None),
    ("temp", None, None),
])
def test_valid_value(metric, value, expected):
    assert weather.valid_value(metric, value) == expected


@pytest.mark.parametrize(("day", "hours"), [(date(2025, 3, 9), 23), (date(2025, 11, 2), 25)])
def test_dst_local_day_has_correct_utc_duration(day, hours):
    start, end, zone = weather.bounds({"timezone": "America/New_York"}, day, day)
    assert zone.key == "America/New_York"
    assert end - start == timedelta(hours=hours)
    assert start.astimezone(zone).date() == day


def test_utc_parsing_and_fractional_timezone_boundaries():
    assert weather.stamp(weather.parse_time("2025-01-01T07:00:00+07:00")) == "2025-01-01T00:00:00Z"
    with pytest.raises(ValueError, match="timezone"):
        weather.parse_time("2025-01-01T00:00:00")
    day = date(2025, 1, 1)
    start, end, _ = weather.bounds({"timezone": "Asia/Kathmandu"}, day, day)
    assert weather.stamp(start) == "2024-12-31T19:00:00Z"
    assert weather.stamp(end) == "2025-01-01T18:00:00Z"


def test_invalid_iana_zone():
    day = date(2025, 1, 1)
    with pytest.raises(HTTPException) as error:
        weather.bounds({"timezone": "Invalid/Zone"}, day, day)
    assert error.value.status_code == 409
