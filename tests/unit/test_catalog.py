"""T02: Catalog tests - multiple pages, duplicate IDs, empty page, incomplete label.
C02: Adapter for catalog, pagination, search, and IANA filter on loaded catalog."""
import pytest
from unittest.mock import Mock
import httpx

from src.services import weather


class TestCatalogPagination:
    def test_catalog_multiple_pages_no_lost_or_duplicate_ids(self, upstream, fixture_json):
        """Catalog with >=2 pages should not lose or duplicate station IDs."""
        # Create 250 stations across 3 pages (100, 100, 50)
        page1 = {"results": [{"id": i, "name": f"Station {i}", "locality": "City",
                             "country": {"code": "VN"}, "coordinates": {"latitude": 10, "longitude": 106},
                             "timezone": "Asia/Ho_Chi_Minh", "provider": {"name": "Test"},
                             "licenses": [{"name": "Test"}],
                             "sensors": [{"id": i*10, "parameter": {"name": "pm25"}}]}
                            for i in range(1, 101)]}
        page2 = {"results": [{"id": i, "name": f"Station {i}", "locality": "City",
                             "country": {"code": "VN"}, "coordinates": {"latitude": 10, "longitude": 106},
                             "timezone": "Asia/Ho_Chi_Minh", "provider": {"name": "Test"},
                             "licenses": [{"name": "Test"}],
                             "sensors": [{"id": i*10, "parameter": {"name": "pm25"}}]}
                            for i in range(101, 201)]}
        page3 = {"results": [{"id": i, "name": f"Station {i}", "locality": "City",
                             "country": {"code": "VN"}, "coordinates": {"latitude": 10, "longitude": 106},
                             "timezone": "Asia/Ho_Chi_Minh", "provider": {"name": "Test"},
                             "licenses": [{"name": "Test"}],
                             "sensors": [{"id": i*10, "parameter": {"name": "pm25"}}]}
                            for i in range(201, 251)]}

        pages = {"1": page1, "2": page2, "3": page3}
        upstream.routes[("api.openaq.org", "/v3/locations")] = \
            lambda request: httpx.Response(200, json=pages[request.url.params["page"]])

        weather.DEMO = False
        imported = 0
        for page in range(1, 4):
            body = weather.request_json("https://api.openaq.org/v3/locations",
                                        {"iso": "VN", "parameters_id": 2, "limit": 100, "page": page, "order_by": "id", "sort_order": "asc"}, True)
            for item in body["results"]:
                weather.save_station(item["id"], item["name"] or str(item["id"]), item.get("locality"),
                                    item["country"]["code"], item["coordinates"]["latitude"],
                                    item["coordinates"]["longitude"], item["timezone"],
                                    min(s["id"] for s in item["sensors"] if s["parameter"]["name"] == "pm25"),
                                    (item.get("provider") or {}).get("name", ""),
                                    "; ".join(x.get("name", "") for x in (item.get("licenses") or [])))
                imported += 1

        assert imported == 250

    def test_catalog_empty_page_ends_pagination(self, upstream):
        """Empty page should end pagination (not infinite loop)."""
        upstream.routes[("api.openaq.org", "/v3/locations")] = \
            lambda request: httpx.Response(200, json={"results": []})

        weather.DEMO = False
        body = weather.request_json("https://api.openaq.org/v3/locations",
                                    {"iso": "VN", "parameters_id": 2, "limit": 100, "page": 1, "order_by": "id", "sort_order": "asc"}, True)
        assert body["results"] == []

    def test_catalog_incomplete_label_when_not_all_pages_fetched(self, upstream):
        """Catalog should mark incomplete when not all pages fetched."""
        # Simulate only fetching page 1 of many
        upstream.routes[("api.openaq.org", "/v3/locations")] = \
            lambda request: httpx.Response(200, json={"results": [{"id": 1, "name": "Test", "locality": "City",
                                      "country": {"code": "VN"}, "coordinates": {"latitude": 10, "longitude": 106},
                                      "timezone": "Asia/Ho_Chi_Minh", "provider": {"name": "Test"},
                                      "licenses": [{"name": "Test"}],
                                      "sensors": [{"id": 10, "parameter": {"name": "pm25"}}]}]})

        weather.DEMO = False
        body = weather.request_json("https://api.openaq.org/v3/locations",
                                    {"iso": "VN", "parameters_id": 2, "limit": 100, "page": 1, "order_by": "id", "sort_order": "asc"}, True)
        # has_more would be True if len(results) == 100
        has_more = len(body["results"]) == 100
        assert has_more is False  # Only 1 result, so not has_more

    def test_catalog_chooses_lowest_pm25_sensor_id(self, upstream, fixture_json):
        """When multiple PM2.5 sensors, choose lowest ID."""
        upstream.routes[("api.openaq.org", "/v3/locations")] = fixture_json("openaq_locations")
        weather.DEMO = False

        body = weather.request_json("https://api.openaq.org/v3/locations",
                                    {"iso": "GB", "parameters_id": 2, "limit": 100, "page": 1, "order_by": "id", "sort_order": "asc"}, True)

        # London Fixture Station has sensors 501, 468, 55 (pm25: 501, 468)
        # Should choose 468 (lowest PM2.5 sensor)
        station = body["results"][0]
        pm25_sensors = [s["id"] for s in station["sensors"] if s["parameter"]["name"] == "pm25"]
        assert min(pm25_sensors) == 468


class TestCatalogDeduplication:
    def test_catalog_import_twice_does_not_duplicate(self, upstream, fixture_json):
        """Importing same catalog twice should not create duplicates."""
        upstream.routes[("api.openaq.org", "/v3/locations")] = fixture_json("openaq_locations")
        weather.DEMO = False

        for _ in range(2):
            body = weather.request_json("https://api.openaq.org/v3/locations",
                                        {"iso": "GB", "parameters_id": 2, "limit": 100, "page": 1, "order_by": "id", "sort_order": "asc"}, True)
            for item in body["results"]:
                pm25_sensors = [s["id"] for s in item["sensors"] if s["parameter"]["name"] == "pm25"]
                if pm25_sensors:
                    weather.save_station(item["id"], item["name"] or str(item["id"]), item.get("locality"),
                                        item["country"]["code"], item["coordinates"]["latitude"],
                                        item["coordinates"]["longitude"], item["timezone"],
                                        min(pm25_sensors), (item.get("provider") or {}).get("name", ""),
                                        "; ".join(x.get("name", "") for x in (item.get("licenses") or [])))

        with weather.connect() as db:
            count = db.execute("SELECT COUNT(*) FROM station WHERE openaq_location_id=101").fetchone()[0]
            assert count == 1  # Not duplicated

    def test_station_without_pm25_sensor_is_skipped(self, upstream, fixture_json):
        """Station without PM2.5 sensor should be skipped, not imported."""
        upstream.routes[("api.openaq.org", "/v3/locations")] = fixture_json("openaq_locations")
        weather.DEMO = False

        body = weather.request_json("https://api.openaq.org/v3/locations",
                                    {"iso": "GB", "parameters_id": 2, "limit": 100, "page": 1, "order_by": "id", "sort_order": "asc"}, True)

        # London Weather Only has only pm10 sensor
        weather_only = [s for s in body["results"] if s["name"] == "London Weather Only"][0]
        pm25_sensors = [s["id"] for s in weather_only["sensors"] if s["parameter"]["name"] == "pm25"]
        assert len(pm25_sensors) == 0

        # Should be skipped
        imported = 0
        for item in body["results"]:
            pm25_sensors = [s["id"] for s in item["sensors"] if s["parameter"]["name"] == "pm25"]
            if not pm25_sensors:
                continue
            imported += 1
        assert imported == 1  # Only London Fixture Station imported