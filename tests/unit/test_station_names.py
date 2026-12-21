from src.services.weather import normalize_station_name


def test_city_name_is_authoritative():
    assert normalize_station_name("Station ABC", "Hanoi", "Hà Nội") == "Hà Nội"


def test_locality_removes_unnecessary_station_name():
    assert normalize_station_name("nồng độ pm", "Hanoi") == "Hanoi"


def test_note_is_removed_from_fallback_name():
    assert normalize_station_name("Bangkok · Open-Meteo fallback") == "Bangkok"


def test_generic_locality_keeps_station_name():
    assert normalize_station_name("ARNOLD", "LA PAZ") == "LA PAZ"
