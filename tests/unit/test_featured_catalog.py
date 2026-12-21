from src.featured_catalog import FEATURED_CITIES, FEATURED_TARGET, haversine_km


def test_featured_catalog_target_is_50():
    assert FEATURED_TARGET == 50
    assert len(FEATURED_CITIES) == 50


def test_featured_catalog_region_allocations():
    from collections import Counter
    counts = Counter(city["region"] for city in FEATURED_CITIES)
    assert counts["Đông Nam Á"] == 12
    assert counts["Đông Bắc Á"] == 10
    assert counts["Châu Âu"] == 10
    assert counts["Bắc Mỹ"] == 10
    assert counts["Khu vực khác"] == 8


def test_featured_catalog_cities_are_unique():
    names = [city["name"].casefold() for city in FEATURED_CITIES]
    assert len(names) == len(set(names))


def test_haversine_smoke():
    assert haversine_km(21.0278, 105.8342, 21.0278, 105.8342) == 0.0
