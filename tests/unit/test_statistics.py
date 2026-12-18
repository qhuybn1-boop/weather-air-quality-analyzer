"""T05, T06: Statistics tests - min/avg/max/coverage, weighted daily/monthly averages."""
import pytest
from zoneinfo import ZoneInfo

from src.services import weather


class TestMetricStatistics:
    def test_min_avg_max_ignore_missing_hour(self):
        """T05: Valid 10, 20, null, 30 in 4 hours -> min=10, avg=20, max=30, count=3, expected=4, coverage=75%."""
        start = weather.parse_time("2025-01-01T00:00:00Z")
        observations = [(weather.stamp(start + i * weather.HOUR), "temp", value)
                        for i, value in enumerate([10, 20, None, 30])]
        points = weather.hourly_points(start, start + 4 * weather.HOUR, observations)
        statistics = weather.metric_statistics(points)

        assert statistics["temp"] == {
            "min": 10, "avg": 20, "max": 30, "valid_count": 3, "expected_count": 4, "coverage": 75.0,
        }
        assert statistics["pm25"] == {
            "min": None, "avg": None, "max": None, "valid_count": 0, "expected_count": 4, "coverage": 0.0,
        }

    def test_all_three_metrics_independent(self):
        """Each metric should have independent statistics."""
        start = weather.parse_time("2025-01-01T00:00:00Z")
        observations = [
            (weather.stamp(start), "temp", 10),
            (weather.stamp(start), "rh", 50),
            (weather.stamp(start), "pm25", 25),
            (weather.stamp(start + weather.HOUR), "temp", 20),
            (weather.stamp(start + weather.HOUR), "rh", 60),
            (weather.stamp(start + weather.HOUR), "pm25", None),
        ]
        points = weather.hourly_points(start, start + 2 * weather.HOUR, observations)
        statistics = weather.metric_statistics(points)

        assert statistics["temp"]["valid_count"] == 2
        assert statistics["rh"]["valid_count"] == 2
        assert statistics["pm25"]["valid_count"] == 1
        assert statistics["temp"]["avg"] == 15
        assert statistics["rh"]["avg"] == 55
        assert statistics["pm25"]["avg"] == 25

    def test_zero_is_valid_value(self):
        """Zero should be counted as valid, not missing."""
        points = [{"temp": value, "rh": None, "pm25": None} for value in (0, None, None)]
        statistics = weather.metric_statistics(points)
        assert statistics["temp"]["valid_count"] == 1
        assert statistics["temp"]["expected_count"] == 3
        assert statistics["temp"]["coverage"] == 33.33
        assert statistics["rh"]["coverage"] == 0

    def test_empty_points_returns_none_coverage(self):
        """Empty points should return None coverage."""
        stats = weather.metric_statistics([])
        assert stats["temp"]["coverage"] is None
        assert stats["temp"]["expected_count"] == 0


class TestAggregation:
    def test_daily_and_monthly_averages_use_valid_hour_weights(self):
        """T06: Daily/monthly averages should be weighted by valid hours, not simple average of daily averages."""
        # 17:00 UTC is midnight of the following day in Hanoi.
        start = weather.parse_time("2025-01-01T16:00:00Z")
        observations = [(weather.stamp(start + i * weather.HOUR), "temp", value)
                        for i, value in enumerate([10, 30, None, 30, 30])]
        points = weather.hourly_points(start, start + 5 * weather.HOUR, observations)
        zone = ZoneInfo("Asia/Ho_Chi_Minh")

        daily = weather.aggregate_points(points, zone, "day")
        assert [(p["time"], p["temp"], p["expected_count"], p["valid_count"]["temp"]) for p in daily] == [
            ("2025-01-01", 10, 1, 1), ("2025-01-02", 30, 4, 3),
        ]
        monthly, = weather.aggregate_points(points, zone, "month")
        assert monthly["time"] == "2025-01"
        # Monthly avg = (10 + 30 + 30 + 30) / 4 = 25, NOT (10 + 30) / 2 = 20
        assert monthly["temp"] == weather.metric_statistics(points)["temp"]["avg"] == 25
        assert monthly["valid_count"]["temp"] == 4
        assert monthly["pm25"] is None

    def test_local_month_boundary(self):
        """Month aggregation should respect local timezone boundaries."""
        start = weather.parse_time("2025-01-31T16:00:00Z")
        points = weather.hourly_points(start, start + 2 * weather.HOUR, [])
        months = weather.aggregate_points(points, ZoneInfo("Asia/Ho_Chi_Minh"), "month")
        assert [point["time"] for point in months] == ["2025-01", "2025-02"]

    def test_dst_spring_forward_23_hours(self):
        """DST spring forward day should have 23 hours."""
        # America/New_York springs forward on 2025-03-09
        day = date(2025, 3, 9)
        start, end, zone = weather.bounds({"timezone": "America/New_York"}, day, day)
        assert zone.key == "America/New_York"
        assert end - start == timedelta(hours=23)
        assert start.astimezone(zone).date() == day

    def test_dst_fall_back_25_hours(self):
        """DST fall back day should have 25 hours."""
        # America/New_York falls back on 2025-11-02
        day = date(2025, 11, 2)
        start, end, zone = weather.bounds({"timezone": "America/New_York"}, day, day)
        assert zone.key == "America/New_York"
        assert end - start == timedelta(hours=25)
        assert start.astimezone(zone).date() == day

    def test_fractional_timezone_kathmandu(self):
        """Fractional timezone (Kathmandu +5:45) should work correctly."""
        day = date(2025, 1, 1)
        start, end, _ = weather.bounds({"timezone": "Asia/Kathmandu"}, day, day)
        assert weather.stamp(start) == "2024-12-31T19:00:00Z"
        assert weather.stamp(end) == "2025-01-01T18:00:00Z"


class TestCoverageCalculation:
    def test_coverage_uses_requested_hours_not_24(self):
        """Coverage should use actual requested hours (23/25 for DST), not assumed 24."""
        day = date(2025, 3, 9)  # DST spring forward
        start, end, zone = weather.bounds({"timezone": "America/New_York"}, day, day)
        hours_count = int((end - start).total_seconds() / 3600)
        assert hours_count == 23  # Not 24

        # Create points for all 23 hours with temp values
        # hourly_points expects observed_at as stamped strings (like from DB)
        observations = [(weather.stamp(start + i * weather.HOUR), "temp", 10.0) for i in range(23)]
        points = weather.hourly_points(start, end, observations)
        stats = weather.metric_statistics(points)
        assert stats["temp"]["expected_count"] == 23
        assert stats["temp"]["coverage"] == 100.0


from datetime import date, timedelta