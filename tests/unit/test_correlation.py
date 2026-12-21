import sqlite3
from datetime import datetime, timezone

from src.services import correlation, weather


def make_db():
    db = sqlite3.connect(":memory:")
    db.row_factory = sqlite3.Row
    db.executescript("""
        CREATE TABLE metric (id INTEGER PRIMARY KEY, code TEXT UNIQUE NOT NULL, name TEXT, unit TEXT);
        CREATE TABLE fetch_run (id INTEGER PRIMARY KEY, station_id INTEGER, source TEXT, dataset TEXT);
        CREATE TABLE measurement (
            id INTEGER PRIMARY KEY, station_id INTEGER, metric_id INTEGER,
            fetch_run_id INTEGER, observed_at TEXT, value REAL
        );
        INSERT INTO metric(id, code) VALUES (1,'temp'),(2,'rh'),(3,'pm25');
    """)
    return db


def add_row(db, hour, code, value, dataset="hours"):
    metric_id = {"temp": 1, "rh": 2, "pm25": 3}[code]
    run_id = db.execute("SELECT id FROM fetch_run WHERE dataset=? LIMIT 1", (dataset,)).fetchone()
    if run_id is None:
        run_id = db.execute("INSERT INTO fetch_run(station_id,source,dataset) VALUES(1,'openaq',?)", (dataset,)).lastrowid
    else:
        run_id = run_id[0]
    db.execute("INSERT INTO measurement(station_id,metric_id,fetch_run_id,observed_at,value) VALUES(1,?,?,?,?)",
               (metric_id, run_id, hour, value))


def test_perfect_positive_and_negative_pairs():
    positive = [{"x": float(i), "y": float(i)} for i in range(5)]
    negative = [{"x": float(i), "y": float(-i)} for i in range(5)]
    assert correlation.pearson_pair(positive, "x", "y")["r"] == 1.0
    assert correlation.pearson_pair(negative, "x", "y")["r"] == -1.0


def test_constant_variable_is_undefined():
    points = [{"temp": 20.0, "pm25": float(i)} for i in range(5)]
    result = correlation.pearson_pair(points, "temp", "pm25")
    assert result["r"] is None
    assert result["insufficient_data"] is True


def test_analyze_filters_outliers_and_tracks_fallback():
    db = make_db()
    for i in range(5):
        hour = f"2026-01-01T{i:02d}:00:00Z"
        add_row(db, hour, "temp", 20.0 + i)
        add_row(db, hour, "rh", 50.0 + i)
        add_row(db, hour, "pm25", 10.0 + i, "mixed-openaq-open-meteo-fallback")
    add_row(db, "2026-01-01T05:00:00Z", "pm25", 2000.0)

    result = correlation.analyze(db, 1, "Test", datetime(2026, 1, 1, tzinfo=timezone.utc), datetime(2026, 1, 2, tzinfo=timezone.utc))
    assert len(result["points"]) == 5
    assert result["outlier_counts"] == {"pm25": 1}
    assert set(result["correlations"]) == {"temp_pm25", "rh_pm25", "temp_rh"}
    assert result["source_counts"]["mixed-openaq-open-meteo-fallback"] == 5


def test_correlation_endpoint(demo_client):
    weather.save_station(900001, "Test Station", "Test", "VN", 10.0, 106.0, "Asia/Ho_Chi_Minh", 900001)
    with weather.connect() as db:
        station_id = db.execute("SELECT id FROM station WHERE openaq_location_id=?", (900001,)).fetchone()["id"]
    response = demo_client.get("/api/correlation", params={
        "station_id": station_id, "start_date": "2026-01-01", "end_date": "2026-01-02",
    })
    assert response.status_code == 200
    data = response.json()
    assert set(data["correlations"]) == {"temp_pm25", "rh_pm25", "temp_rh"}
