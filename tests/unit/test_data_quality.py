"""T07, T08: Data quality labels - complete/incomplete/missing_metric/unknown/no_hours."""
import pytest
from src.services import weather


class TestDataQualityLabels:
    @pytest.mark.parametrize(("values", "fetched", "label"), [
        ([(1, 2, 3), (4, 5, 6)], (True, True), "complete"),
        ([(1, 2, 3), (4, 5, None)], (True, True), "incomplete"),
        ([(1, 2, None), (4, 5, None)], (True, True), "missing_metric"),
        ([(1, 2, None), (4, 5, None)], (False, True), "unknown"),
        ([], (True, True), "no_hours"),
    ])
    def test_data_quality_labels(self, values, fetched, label):
        points = [dict(zip(weather.METRICS, metrics)) for metrics in values]
        statistics = weather.metric_statistics(points)
        sources = dict(zip(("openaq", "openmeteo"), fetched))
        assert weather.data_quality(statistics, sources, len(points)) == label

    def test_complete_requires_all_three_metrics_full(self):
        points = [{"temp": 10.0, "rh": 50.0, "pm25": 25.0} for _ in range(48)]
        statistics = weather.metric_statistics(points)
        fetched = {"openaq": True, "openmeteo": True}
        assert weather.data_quality(statistics, fetched, 48) == "complete"

    def test_incomplete_when_some_hours_missing(self):
        points = []
        for i in range(48):
            if i % 10 == 0:
                points.append({"temp": 10.0, "rh": 50.0, "pm25": None})
            else:
                points.append({"temp": 10.0, "rh": 50.0, "pm25": 25.0})
        statistics = weather.metric_statistics(points)
        fetched = {"openaq": True, "openmeteo": True}
        assert weather.data_quality(statistics, fetched, 48) == "incomplete"

    def test_missing_metric_when_one_metric_all_null(self):
        points = [{"temp": 10.0, "rh": 50.0, "pm25": None} for _ in range(48)]
        statistics = weather.metric_statistics(points)
        fetched = {"openaq": True, "openmeteo": True}
        assert weather.data_quality(statistics, fetched, 48) == "missing_metric"

    def test_unknown_when_sources_not_fully_fetched(self):
        points = [{"temp": 10.0, "rh": 50.0, "pm25": 25.0} for _ in range(48)]
        statistics = weather.metric_statistics(points)
        fetched = {"openaq": False, "openmeteo": True}
        assert weather.data_quality(statistics, fetched, 48) == "unknown"

    def test_no_hours_when_empty_range(self):
        points = []
        statistics = weather.metric_statistics(points)
        fetched = {"openaq": True, "openmeteo": True}
        assert weather.data_quality(statistics, fetched, 0) == "no_hours"

    def test_not_loaded_not_marked_as_missing(self):
        points = []
        statistics = weather.metric_statistics(points)
        fetched = {"openaq": False, "openmeteo": False}
        assert weather.data_quality(statistics, fetched, 0) == "no_hours"

        points = [{"temp": 10.0, "rh": 50.0, "pm25": 25.0}]
        statistics = weather.metric_statistics(points)
        fetched = {"openaq": False, "openmeteo": True}
        assert weather.data_quality(statistics, fetched, 1) == "unknown"


class TestCoveragePercent:
    def test_coverage_uses_expected_count_not_24(self):
        points = [{"temp": 10.0, "rh": None, "pm25": None} for _ in range(23)]
        statistics = weather.metric_statistics(points)
        assert statistics["temp"]["expected_count"] == 23
        assert statistics["temp"]["coverage"] == 100.0

    def test_coverage_rounds_to_two_decimals(self):
        # 1 valid out of 3 expected hours -> 33.33%
        points = [
            {"temp": 10.0, "rh": None, "pm25": None},
            {"temp": None, "rh": None, "pm25": None},
            {"temp": None, "rh": None, "pm25": None},
        ]
        statistics = weather.metric_statistics(points)
        assert statistics["temp"]["coverage"] == round(100/3, 2)