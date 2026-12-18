"""T03: Search by name/country, filter by IANA, empty page results."""
import pytest

from src.services import weather


class TestStationSearchAndFilter:
    @pytest.fixture(autouse=True)
    def setup_demo(self, demo_client):
        # demo_client fixture already sets DEMO=True and seeds demo data
        pass

    def test_search_by_station_name_case_insensitive(self, demo_client):
        """Search should be case-insensitive."""
        # Search "hà nội" (lowercase)
        response = demo_client.get("/api/stations", params={"q": "hà nội"})
        assert response.status_code == 200
        items = response.json()["items"]
        assert len(items) == 1
        assert items[0]["openaq_location_id"] == -1

        # Search "HÀ NỘI" (uppercase)
        response = demo_client.get("/api/stations", params={"q": "HÀ NỘI"})
        assert response.status_code == 200
        items = response.json()["items"]
        assert len(items) == 1

    def test_search_by_country_code(self, demo_client):
        """Search by country code should work."""
        response = demo_client.get("/api/stations", params={"q": "VN"})
        assert response.status_code == 200
        items = response.json()["items"]
        assert len(items) == 1
        assert items[0]["country"] == "VN"

    def test_search_by_partial_name(self, demo_client):
        """Search by partial name should work."""
        response = demo_client.get("/api/stations", params={"q": "Tokyo"})
        assert response.status_code == 200
        items = response.json()["items"]
        assert len(items) == 1
        assert "Tokyo" in items[0]["name"]

    def test_filter_by_timezone_iana(self, demo_client):
        """Filter by IANA timezone should work."""
        response = demo_client.get("/api/stations", params={"timezone_name": "Asia/Tokyo"})
        assert response.status_code == 200
        items = response.json()["items"]
        assert len(items) == 1
        assert items[0]["timezone"] == "Asia/Tokyo"

    def test_combined_search_and_timezone_filter(self, demo_client):
        """Combined search and timezone filter should narrow results."""
        # Tokyo with wrong timezone should return empty
        response = demo_client.get("/api/stations", params={"q": "Tokyo", "timezone_name": "Europe/London"})
        assert response.status_code == 200
        items = response.json()["items"]
        assert len(items) == 0

    def test_empty_result_returns_empty_list_not_error(self, demo_client):
        """Non-matching search should return empty list, not error."""
        response = demo_client.get("/api/stations", params={"q": "not-a-station"})
        assert response.status_code == 200
        items = response.json()["items"]
        assert len(items) == 0
        assert response.json()["total"] == 0

    def test_pagination_empty_page_returns_empty(self, demo_client):
        """Page beyond results should return empty list."""
        response = demo_client.get("/api/stations", params={"page": 100, "page_size": 20})
        assert response.status_code == 200
        items = response.json()["items"]
        assert len(items) == 0

    def test_timezone_list_returns_all_unique_timezones(self, demo_client):
        """Timezone list should contain all unique IANA zones from catalog."""
        response = demo_client.get("/api/stations")
        assert response.status_code == 200
        timezones = response.json()["timezones"]
        assert "Asia/Ho_Chi_Minh" in timezones
        assert "Asia/Tokyo" in timezones
        assert "Europe/London" in timezones

    def test_search_validation_start_date_requires_end_date(self, demo_client):
        """Providing only start_date should return 422."""
        response = demo_client.get("/api/stations", params={"start_date": "2025-01-01"})
        assert response.status_code == 422

    def test_search_validation_end_date_requires_start_date(self, demo_client):
        """Providing only end_date should return 422."""
        response = demo_client.get("/api/stations", params={"end_date": "2025-01-01"})
        assert response.status_code == 422