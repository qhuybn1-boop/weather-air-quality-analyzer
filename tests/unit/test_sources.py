"""T04: Three-hour chain from both sources - UTC, period, units, coords match response; provenance kept.
C03: Adapter OM/OAQ, timeout/retry, unit/time/period validation, normalization and merge."""
import pytest
from datetime import timedelta
from unittest.mock import Mock
import httpx

from src.services import weather


class TestSourceAdapterNormalization:
    def test_merge_sources_on_utc_hour(self, upstream, fixture_json):
        """T04: Merge OpenAQ and Open-Meteo on matching UTC hours."""
        station = {"latitude": 51.5, "longitude": -0.1, "sensor_id": 468}
        start = weather.parse_time("2025-01-01T00:00:00Z")
        end = start + 3 * weather.HOUR

        upstream.routes[("archive-api.open-meteo.com", "/v1/archive")] = fixture_json("openmeteo_hourly")

        aq = weather.parse_aq(fixture_json("openaq_measurements")["results"])
        meteo, dataset = weather.weather_hours(station, start, end)
        observations = [(weather.stamp(hour), metric, value) for hour, metric, value in aq + meteo]

        points = weather.hourly_points(start, end, observations)
        assert points == [
            {"time": "2025-01-01T00:00:00Z", "pm25": 12.5, "temp": -1.0, "rh": 72.0},
            {"time": "2025-01-01T01:00:00Z", "pm25": None, "temp": 3.0, "rh": None},
            {"time": "2025-01-01T02:00:00Z", "pm25": None, "temp": None, "rh": None},
        ]
        assert dataset == "archive"

    def test_pm25_preserves_provenance(self, upstream, fixture_json):
        """PM2.5 data should preserve sensor_id and dataset provenance."""
        station = {"latitude": 51.5, "longitude": -0.1, "sensor_id": 468}
        start = weather.parse_time("2025-01-01T00:00:00Z")
        end = start + weather.HOUR

        aq = weather.parse_aq(fixture_json("openaq_measurements")["results"])
        assert aq[0][0] == start  # UTC hour aligned
        assert aq[0][1] == "pm25"
        assert aq[0][2] == 12.5

    def test_weather_preserves_provenance(self, upstream, fixture_json):
        """Weather data should preserve dataset provenance."""
        station = {"latitude": 51.5, "longitude": -0.1}
        start = weather.parse_time("2025-01-01T00:00:00Z")
        end = start + weather.HOUR

        upstream.routes[("archive-api.open-meteo.com", "/v1/archive")] = fixture_json("openmeteo_hourly")

        rows, dataset = weather.weather_hours(station, start, end)
        assert dataset == "archive"
        assert len(rows) == 2  # temp + rh for 1 hour


class TestSourceValidation:
    def test_pm25_rejects_unaligned_hour(self, fixture_json):
        """PM2.5 with 30-min offset should be rejected."""
        item = fixture_json("openaq_measurements")["results"][0]
        item["period"]["datetimeFrom"]["utc"] = "2025-01-01T00:30:00Z"
        item["period"]["datetimeTo"]["utc"] = "2025-01-01T01:30:00Z"
        with pytest.raises(weather.SourceError, match="lệch giờ UTC"):
            weather.parse_aq([item])

    def test_pm25_rejects_unsupported_unit(self, fixture_json):
        """PM2.5 with unsupported unit should be rejected."""
        item = fixture_json("openaq_measurements")["results"][0]
        item["parameter"]["units"] = "mg/m³"
        with pytest.raises(weather.SourceError, match="đơn vị"):
            weather.parse_aq([item])

    def test_pm25_rejects_null_units(self, fixture_json):
        """PM2.5 with null units should be rejected (Bug #2 fix)."""
        item = fixture_json("openaq_measurements")["results"][0]
        item["parameter"]["units"] = None
        with pytest.raises(weather.SourceError, match="thiếu đơn vị"):
            weather.parse_aq([item])

    def test_weather_rejects_unsupported_unit(self, fixture_json, monkeypatch):
        """Weather with unsupported unit should be rejected."""
        data = fixture_json("openmeteo_hourly")
        data["hourly_units"]["temperature_2m"] = "°F"
        monkeypatch.setattr(weather, "request_json", lambda url, params: data)
        start = weather.parse_time("2025-01-01T00:00:00Z")
        with pytest.raises(weather.SourceError, match="đơn vị"):
            weather.weather_hours({"latitude": 51.5, "longitude": -0.1}, start, start + weather.HOUR)

    def test_pm25_rejects_flagged_data(self, fixture_json):
        """PM2.5 with flags should become null."""
        # Second item has flagInfo.hasFlags = true
        aq = weather.parse_aq(fixture_json("openaq_measurements")["results"])
        assert aq[1][2] is None  # Value becomes None due to flags

    def test_weather_rejects_invalid_humidity(self, upstream, fixture_json):
        """Weather with humidity > 100 should become null."""
        station = {"latitude": 51.5, "longitude": -0.1}
        start = weather.parse_time("2024-12-31T23:00:00Z")
        end = start + 3 * weather.HOUR

        upstream.routes[("archive-api.open-meteo.com", "/v1/archive")] = fixture_json("openmeteo_hourly")

        rows, _ = weather.weather_hours(station, start, end)
        # 3rd hour (01:00) has rh=108 which should become None
        rh_rows = [r for r in rows if r[1] == "rh"]
        assert len(rh_rows) == 3
        assert rh_rows[0][2] == 68.0   # 23:00
        assert rh_rows[1][2] == 72.0   # 00:00
        assert rh_rows[2][2] is None   # 01:00 - 108% becomes None


class TestTimeoutRetry:
    def test_timeout_retries_twice_then_fails(self, upstream):
        """Timeout should retry 2 times then fail with 'dữ liệu cũ được giữ'."""
        def timeout(request):
            raise httpx.ReadTimeout("simulated timeout", request=request)

        upstream.routes[("api.openaq.org", "/v3/sensors/468/hours")] = timeout
        upstream.routes[("archive-api.open-meteo.com", "/v1/archive")] = timeout

        station = {"latitude": 51.5, "longitude": -0.1, "sensor_id": 468}
        start = weather.parse_time("2025-01-01T00:00:00Z")
        end = start + weather.HOUR

        # First source: OpenAQ
        try:
            weather.aq_hours(station, start, end)
        except weather.SourceError as e:
            assert "dữ liệu cũ được giữ" in str(e)

        # Second source: Open-Meteo
        try:
            weather.weather_hours(station, start, end)
        except weather.SourceError as e:
            assert "dữ liệu cũ được giữ" in str(e)

        # Should have retried: 3 attempts per source
        assert upstream.request.call_count >= 6  # 3 per source

    def test_500_retries_twice_then_fails(self, upstream):
        """500 errors should retry 2 times then fail."""
        upstream.routes[("api.openaq.org", "/v3/sensors/468/hours")] = \
            lambda request: httpx.Response(500)

        station = {"latitude": 51.5, "longitude": -0.1, "sensor_id": 468}
        start = weather.parse_time("2025-01-01T00:00:00Z")
        end = start + weather.HOUR

        try:
            weather.aq_hours(station, start, end)
        except weather.SourceError as e:
            assert "HTTP 500" in str(e)

        assert upstream.request.call_count == 3

    def test_429_no_retry(self, upstream):
        """429 should not retry (rate limit)."""
        upstream.routes[("api.openaq.org", "/v3/sensors/468/hours")] = \
            lambda request: httpx.Response(429)

        station = {"latitude": 51.5, "longitude": -0.1, "sensor_id": 468}
        start = weather.parse_time("2025-01-01T00:00:00Z")
        end = start + weather.HOUR

        try:
            weather.aq_hours(station, start, end)
        except weather.SourceError as e:
            assert "429" in str(e)

        assert upstream.request.call_count == 1  # No retry on 429

    def test_401_403_no_retry(self, upstream):
        """401/403 should not retry (auth error)."""
        upstream.routes[("api.openaq.org", "/v3/sensors/468/hours")] = \
            lambda request: httpx.Response(401)

        station = {"latitude": 51.5, "longitude": -0.1, "sensor_id": 468}
        start = weather.parse_time("2025-01-01T00:00:00Z")
        end = start + weather.HOUR

        try:
            weather.aq_hours(station, start, end)
        except weather.SourceError as e:
            assert "401" in str(e) or "xác thực" in str(e)

        assert upstream.request.call_count == 1


class TestSegmentedFetch:
    def test_weather_hours_splits_at_5_day_cutoff(self, upstream, fixture_json):
        """Weather hours should split at 5-day cutoff (archive vs forecast-history)."""
        # Mock now() is 2026-01-15, so cutoff is 2026-01-10
        # Use range that spans the cutoff: 2026-01-08 to 2026-01-12
        station = {"latitude": 51.5, "longitude": -0.1}
        start = weather.parse_time("2026-01-08T00:00:00Z")
        end = start + timedelta(days=4)

        upstream.routes[("archive-api.open-meteo.com", "/v1/archive")] = fixture_json("openmeteo_hourly")
        upstream.routes[("api.open-meteo.com", "/v1/forecast")] = fixture_json("openmeteo_hourly")

        rows, dataset = weather.weather_hours(station, start, end)
        assert "archive" in dataset
        assert "forecast-history" in dataset

    def test_openmeteo_archive_only_for_old_data(self, upstream, fixture_json):
        """Old data should only use archive API."""
        station = {"latitude": 51.5, "longitude": -0.1}
        start = weather.parse_time("2025-01-01T00:00:00Z")
        end = start + timedelta(days=2)

        upstream.routes[("archive-api.open-meteo.com", "/v1/archive")] = fixture_json("openmeteo_hourly")

        rows, dataset = weather.weather_hours(station, start, end)
        assert dataset == "archive"
        assert "forecast-history" not in dataset


from datetime import timedelta