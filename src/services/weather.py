from __future__ import annotations

import math
import os
import sqlite3
import threading
import time
from collections import defaultdict
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import httpx
from dotenv import load_dotenv
from fastapi import HTTPException


# 1. CONFIGURATION / TIME / VALIDATION
ROOT = Path(__file__).resolve().parents[2]
UTC = timezone.utc
HOUR = timedelta(hours=1)
METRICS = {"temp": (1, "Nhiệt độ", "°C"), "rh": (2, "Độ ẩm", "%"),
           "pm25": (3, "PM2.5", "µg/m³")}
DEMO = False
DB_PATH = ROOT / ".runtime" / "weather.db"
WRITE_LOCK = threading.Lock()
SCHEDULE_LOCK = threading.Lock()
SCHEDULE = {"station_id": None, "next_run": None, "last_run": None, "last_status": None, "last_error": None}
SCHEDULE_STOP = threading.Event()


def now():
    return datetime.now(UTC)


def stamp(dt):
    return dt.astimezone(UTC).isoformat(timespec="seconds").replace("+00:00", "Z")


def parse_time(value):
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if dt.tzinfo is None:
        raise ValueError("Timestamp must carry timezone")
    return dt.astimezone(UTC)


def valid_value(code, value):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        return None
    if (code == "rh" and not 0 <= value <= 100) or (code == "pm25" and value < 0):
        return None
    return float(value)


def bounds(station, start, end):
    try:
        tz = ZoneInfo(station["timezone"])
    except (ZoneInfoNotFoundError, TypeError):
        raise HTTPException(409, "Trạm chưa có múi giờ IANA hợp lệ.")
    if end < start or end > now().astimezone(tz).date():
        raise HTTPException(422, "Khoảng ngày sai hoặc nằm trong tương lai.")
    if (end - start).days >= 366:
        raise HTTPException(422, "Bản test cho phép tối đa 366 ngày mỗi lần; hãy chia khoảng.")
    a = datetime.combine(start, datetime.min.time(), tz).astimezone(UTC)
    b = datetime.combine(end + timedelta(days=1), datetime.min.time(), tz).astimezone(UTC)
    # Canonical UTC hourly intervals fully contained in requested local dates.
    if a.minute or a.second:
        a = a.replace(minute=0, second=0) + HOUR
    b = min(b.replace(minute=0, second=0), now().replace(minute=0, second=0, microsecond=0))
    return a, max(a, b), tz


# 2. SQLITE: the user's four-table model; sensor provenance is explicit.
@contextmanager
def connect():
    conn = sqlite3.connect(str(DB_PATH), timeout=5)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON")
    try:
        with conn:
            yield conn
    finally:
        conn.close()


def migrate_featured_catalog(db):
    existing = {row[1] for row in db.execute("PRAGMA table_info(station)")}
    columns = {
        "city_name": "TEXT",
        "utc_bucket": "TEXT",
        "region": "TEXT",
        "catalog_source": "TEXT NOT NULL DEFAULT 'openaq'",
        "is_representative": "INTEGER NOT NULL DEFAULT 0",
        "representative_rank": "INTEGER",
        "ranking_score": "REAL",
        "is_active": "INTEGER NOT NULL DEFAULT 1",
        "dedupe_key": "TEXT",
        "catalog_snapshot_id": "TEXT",
        "selected_at": "TEXT",
        "deactivated_at": "TEXT",
    }
    for name, definition in columns.items():
        if name not in existing:
            db.execute(f"ALTER TABLE station ADD COLUMN {name} {definition}")
    db.execute("CREATE INDEX IF NOT EXISTS station_featured ON station(is_representative,is_active,region,representative_rank)")
    db.execute("CREATE INDEX IF NOT EXISTS station_city ON station(is_active,city_name,country)")
    db.execute("""CREATE TABLE IF NOT EXISTS catalog_snapshot (
        id TEXT PRIMARY KEY, target_count INTEGER NOT NULL, selected_count INTEGER NOT NULL,
        status TEXT NOT NULL, backup_path TEXT, created_at TEXT NOT NULL, completed_at TEXT,
        result_json TEXT, error_message TEXT)""")


def init_db():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with connect() as db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS station (
          id INTEGER PRIMARY KEY, openaq_location_id INTEGER UNIQUE NOT NULL,
          name TEXT NOT NULL, locality TEXT, country TEXT, latitude REAL NOT NULL,
          longitude REAL NOT NULL, timezone TEXT NOT NULL, sensor_id INTEGER,
          provider TEXT, license TEXT);
        CREATE TABLE IF NOT EXISTS metric (
          id INTEGER PRIMARY KEY, code TEXT UNIQUE NOT NULL, name TEXT NOT NULL, unit TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS fetch_run (
          id INTEGER PRIMARY KEY, station_id INTEGER NOT NULL REFERENCES station(id),
          source TEXT NOT NULL, range_start TEXT NOT NULL, range_end TEXT NOT NULL,
          fetched_at TEXT NOT NULL, status TEXT NOT NULL, error_message TEXT,
          sensor_id INTEGER, dataset TEXT);
        CREATE TABLE IF NOT EXISTS measurement (
          id INTEGER PRIMARY KEY, station_id INTEGER NOT NULL REFERENCES station(id),
          metric_id INTEGER NOT NULL REFERENCES metric(id),
          fetch_run_id INTEGER NOT NULL REFERENCES fetch_run(id), observed_at TEXT NOT NULL,
          value REAL, UNIQUE(station_id, metric_id, observed_at));
        CREATE INDEX IF NOT EXISTS measurement_range ON measurement(station_id, observed_at);
        CREATE INDEX IF NOT EXISTS fetch_range ON fetch_run(station_id, source, range_start, range_end);
        """)
        for code, (mid, name, unit) in METRICS.items():
            db.execute("INSERT OR IGNORE INTO metric VALUES(?,?,?,?)", (mid, code, name, unit))
        db.execute("UPDATE fetch_run SET status='error',error_message='Tác vụ bị ngắt khi khởi động lại.' WHERE status='running'")
        migrate_featured_catalog(db)
        normalize_existing_station_names(db)
        db.execute("UPDATE fetch_run SET status='error',error_message='Tác vụ bị ngắt khi khởi động lại.' WHERE status='running'")


def get_station(sid):
    with connect() as db:
        row = db.execute("SELECT * FROM station WHERE id=?", (sid,)).fetchone()
    if row is None:
        raise HTTPException(404, "Không tìm thấy trạm.")
    return dict(row)


def normalize_station_name(name, locality=None, city_name=None):
    if city_name:
        return str(city_name).strip()
    if locality:
        locality = str(locality).strip()
        if locality.casefold() not in {"city", "n/a", "unknown", "locality", ""}:
            return locality
    cleaned = str(name or "").strip()
    for separator in (" · ", " - Open-Meteo", " · Open-Meteo", " | "):
        cleaned = cleaned.split(separator, 1)[0].strip()
    return cleaned or "Địa điểm"


def normalize_existing_station_names(db):
    for row in db.execute("SELECT id,name,locality,city_name FROM station"):
        cleaned = normalize_station_name(row["name"], row["locality"], row["city_name"])
        if cleaned != row["name"]:
            db.execute("UPDATE station SET name=? WHERE id=?", (cleaned, row["id"]))


def save_station(location_id, name, locality, country, lat, lon, tz, sensor, provider="", license_text="", db=None):
    ZoneInfo(tz)
    name = normalize_station_name(name, locality)
    sql = """INSERT INTO station(openaq_location_id,name,locality,country,latitude,longitude,timezone,sensor_id,provider,license)
            VALUES(?,?,?,?,?,?,?,?,?,?) ON CONFLICT(openaq_location_id) DO UPDATE SET
            name=excluded.name,locality=excluded.locality,country=excluded.country,
            latitude=excluded.latitude,longitude=excluded.longitude,timezone=excluded.timezone,
            provider=excluded.provider,license=excluded.license,sensor_id=excluded.sensor_id"""
    params = (location_id, name, locality, country, lat, lon, tz, sensor, provider, license_text)
    if db is not None:
        db.execute(sql, params)
        return
    with connect() as db:
        db.execute(sql, params)


def record_run(station, source, a, b, rows, status, message=None, dataset=None):
    # Whole segment and its values are committed atomically. A failed request never erases old data.
    with connect() as db:
        rid = db.execute("""INSERT INTO fetch_run(station_id,source,range_start,range_end,fetched_at,status,error_message,sensor_id,dataset)
            VALUES(?,?,?,?,?,?,?,?,?)""", (station["id"], source, stamp(a), stamp(b), stamp(now()),
            status, message, station["sensor_id"] if source == "openaq" else None, dataset)).lastrowid
        for dt, code, value in rows:
            if a <= dt and dt + HOUR <= b:
                db.execute("""INSERT INTO measurement(station_id,metric_id,fetch_run_id,observed_at,value)
                    VALUES(?,?,?,?,?) ON CONFLICT(station_id,metric_id,observed_at)
                    DO UPDATE SET value=excluded.value,fetch_run_id=excluded.fetch_run_id""",
                    (station["id"], METRICS[code][0], rid, stamp(dt), valid_value(code, value)))


# 3. EXTERNAL API ADAPTERS. No raw upstream errors or credentials are returned/logged.
class SourceError(Exception):
    pass


def api_key():
    load_dotenv(ROOT / ".env", override=True)
    key = os.getenv("OPENAQ_API_KEY", "").strip()
    if not key:
        raise SourceError("Thiếu OPENAQ_API_KEY trong .env. Thêm khóa rồi thử lại.")
    return key


def request_json(url, params, aq=False):
    headers = {"X-API-Key": api_key()} if aq else {}
    for attempt in range(3):
        try:
            with httpx.Client(timeout=30, follow_redirects=False) as client:
                response = client.get(url, params=params, headers=headers)
            if response.status_code == 429:
                raise SourceError("Nguồn giới hạn lượt gọi (429). Chờ rồi cập nhật lại.")
            if response.status_code >= 500 and attempt < 2:
                time.sleep((2, 5)[attempt]); continue
            if response.status_code != 200:
                raise SourceError(f"Nguồn trả HTTP {response.status_code}. Kiểm tra quyền, ID và tham số.")
            body = response.json()
            if not isinstance(body, dict):
                raise ValueError()
            return body
        except (httpx.TimeoutException, httpx.NetworkError):
            if attempt < 2:
                time.sleep((2, 5)[attempt]); continue
            raise SourceError("Nguồn quá chậm hoặc không kết nối được; dữ liệu cũ được giữ.")
        except (ValueError, httpx.HTTPError):
            raise SourceError("Nguồn trả JSON hoặc phản hồi không hợp lệ.")


def parse_aq(rows):
    out = []
    for item in rows:
        try:
            param = item["parameter"]
            raw_unit = param.get("units")
            if raw_unit is None:
                raise SourceError("PM2.5 thiếu đơn vị (units: null).")
            unit = raw_unit.replace("μ", "µ").replace("³", "3")
            if param["name"] != "pm25" or unit not in ("µg/m3", "ug/m3"):
                raise ValueError()
            period = item["period"]
            a = parse_time(period["datetimeFrom"]["utc"])
            b = parse_time(period["datetimeTo"]["utc"])
            if b - a != HOUR or a.minute or a.second or a.microsecond:
                raise SourceError("PM2.5 có khoảng đo lệch giờ UTC; chưa hỗ trợ ghép, không tự làm tròn.")
            value = None if (item.get("flagInfo") or {}).get("hasFlags") else item.get("value")
            out.append((a, "pm25", valid_value("pm25", value)))
        except (KeyError, TypeError, ValueError, AttributeError) as exc:
            if isinstance(exc, SourceError):
                raise
            raise SourceError("Cấu trúc, đơn vị hoặc period PM2.5 chưa được hỗ trợ.")
    return out


def aq_hours(station, a, b):
    if station["sensor_id"] is None:
        raise SourceError("Trạm chưa có cảm biến PM2.5 được chọn.")
    rows, seen = [], set()
    for page in range(1, 201):
        body = request_json(f"https://api.openaq.org/v3/sensors/{station['sensor_id']}/hours",
            {"datetime_from": stamp(a), "datetime_to": stamp(b), "limit": 1000, "page": page}, True)
        raw = body.get("results")
        if not isinstance(raw, list):
            raise SourceError("OpenAQ thiếu danh sách results.")
        parsed = parse_aq(raw)
        fingerprint = tuple(stamp(x[0]) for x in parsed)
        if raw and fingerprint in seen:
            raise SourceError("OpenAQ lặp trang; dừng để tránh vòng lặp vô hạn.")
        seen.add(fingerprint)
        rows.extend(parsed)
        if len(raw) < 1000:
            return rows
        time.sleep(1.1)
    raise SourceError("Vượt giới hạn an toàn 200 trang; hãy chia nhỏ khoảng.")


def weather_hours(station, a, b):
    # Recent 5 UTC days use forecast history; older days use archive. Disjoint ranges, no duplicates.
    # Each sub-range is committed independently so a failure in one doesn't lose the other.
    cut = datetime.combine(now().date() - timedelta(days=5), datetime.min.time(), UTC)
    all_rows, all_datasets = [], []
    for left, right, recent in ((a, min(b, cut), False), (max(a, cut), b, True)):
        if right <= left:
            continue
        host = "api.open-meteo.com/v1/forecast" if recent else "archive-api.open-meteo.com/v1/archive"
        body = request_json("https://" + host, {"latitude": station["latitude"], "longitude": station["longitude"],
            "start_date": left.date().isoformat(), "end_date": (right-timedelta(seconds=1)).date().isoformat(),
            "hourly": "temperature_2m,relative_humidity_2m", "timezone": "UTC"})
        try:
            hourly = body["hourly"]
            units = body["hourly_units"]
            if units["temperature_2m"] != "°C" or units["relative_humidity_2m"] != "%":
                raise ValueError()
            times, temps, rhs = hourly["time"], hourly["temperature_2m"], hourly["relative_humidity_2m"]
            if not len(times) == len(temps) == len(rhs):
                raise ValueError()
            rows = []
            for t, temp, rh in zip(times, temps, rhs):
                dt = datetime.fromisoformat(t).replace(tzinfo=UTC)
                if left <= dt < right:
                    rows.extend([(dt, "temp", valid_value("temp", temp)), (dt, "rh", valid_value("rh", rh))])
            all_rows.extend(rows)
            all_datasets.append("forecast-history" if recent else "archive")
        except (KeyError, TypeError, ValueError):
            raise SourceError("Open-Meteo trả chuỗi giờ hoặc đơn vị không hợp lệ.")
    return all_rows, "+".join(all_datasets)


def openmeteo_pm25_hours(station, a, b):
    """Fetch gridded PM2.5 for missing OpenAQ hours."""
    all_rows = []
    cut = datetime.combine(now().date() - timedelta(days=5), datetime.min.time(), UTC)
    for left, right in ((a, min(b, cut)), (max(a, cut), b)):
        if right <= left:
            continue
        host = "air-quality-api.open-meteo.com/v1/air-quality"
        body = request_json("https://" + host, {
            "latitude": station["latitude"],
            "longitude": station["longitude"],
            "hourly": "pm2_5",
            "start_date": left.date().isoformat(),
            "end_date": (right - timedelta(seconds=1)).date().isoformat(),
            "timezone": "UTC",
        })
        try:
            hourly = body["hourly"]
            units = body["hourly_units"]
            if units.get("pm2_5") not in ("μg/m³", "µg/m³", "ug/m3"):
                raise ValueError()
            times = hourly["time"]
            values = hourly["pm2_5"]
            if not len(times) == len(values):
                raise ValueError()
            for time_text, value in zip(times, values):
                dt = datetime.fromisoformat(time_text).replace(tzinfo=UTC)
                if left <= dt < right:
                    all_rows.append((dt, "pm25", valid_value("pm25", value)))
        except (KeyError, TypeError, ValueError, AttributeError):
            raise SourceError("Open-Meteo không trả PM2.5 hợp lệ cho khoảng dữ liệu.")
    if not all_rows:
        raise SourceError("Open-Meteo không có giờ PM2.5 trong khoảng yêu cầu.")
    return all_rows


def merge_pm25_fallback(station, a, b, openaq_rows):
    """Keep valid OpenAQ values and fill only missing hours from Open-Meteo."""
    openaq_by_time = {stamp(dt): value for dt, code, value in openaq_rows if code == "pm25"}
    fallback_rows = openmeteo_pm25_hours(station, a, b)
    merged = []
    fallback_count = 0
    for dt, code, fallback_value in fallback_rows:
        key = stamp(dt)
        observed = openaq_by_time.get(key)
        if observed is None:
            merged.append((dt, "pm25", fallback_value))
            if fallback_value is not None:
                fallback_count += 1
        else:
            merged.append((dt, "pm25", observed))
    return merged, fallback_count


# 4. SERVICES: samples are isolated; refresh and reads work against the same model.
def seed_demo():
    for lid, name, country, lat, lon, tz in [
        (-1, "Hà Nội · mẫu đầy đủ", "VN", 21.0245, 105.84117, "Asia/Ho_Chi_Minh"),
        (-2, "Tokyo · mẫu thiếu giờ", "JP", 35.6895, 139.6917, "Asia/Tokyo"),
        (-3, "London · mẫu thiếu PM2.5", "GB", 51.5085, -0.1257, "Europe/London")]:
        save_station(lid, name, name.split(" ·")[0], country, lat, lon, tz, abs(lid), "Dữ liệu mẫu", "Synthetic demo")


def sample_rows(station, a, b, source):
    rows, t = [], a
    while t < b:
        wave = math.sin(t.timestamp()/3600/24*math.tau)
        values = {"temp": 24 + 5*wave, "rh": 65 - 15*wave, "pm25": 25 + 12*wave}
        for code in (("pm25",) if source == "openaq" else ("temp", "rh")):
            v = round(values[code], 2)
            if station["openaq_location_id"] == -2 and t.hour % 7 == 0:
                v = None
            if station["openaq_location_id"] == -3 and code == "pm25":
                v = None
            rows.append((t, code, v))
        t += HOUR
    return rows


def refresh_service(station, a, b):
    results = []
    for source in ("openaq", "openmeteo"):
        left, failures, successes = a, [], 0
        while left < b:
            right = min(left + timedelta(days=7), b)
            try:
                if DEMO:
                    rows, dataset = sample_rows(station, left, right, source), "synthetic"
                elif source == "openaq":
                    try:
                        openaq_rows = aq_hours(station, left, right)
                        aq_error = None
                    except SourceError as exc:
                        openaq_rows = []
                        aq_error = str(exc)
                    try:
                        rows, fallback_count = merge_pm25_fallback(station, left, right, openaq_rows)
                        if aq_error:
                            dataset = "open-meteo-fallback-after-openaq-error"
                            fallback_message = f"OpenAQ: {aq_error}; Open-Meteo fallback đã bổ sung {fallback_count} giờ."
                        elif fallback_count:
                            dataset = "mixed-openaq-open-meteo-fallback"
                            fallback_message = f"OpenAQ thiếu dữ liệu; Open-Meteo fallback đã bổ sung {fallback_count} giờ."
                        else:
                            dataset = "hours"
                            fallback_message = None
                        record_run(station, source, left, right, rows, "success",
                                   fallback_message, dataset=dataset)
                        successes += 1
                        left = right
                        continue
                    except SourceError as exc:
                        raise SourceError(f"OpenAQ/PM2.5 fallback: {aq_error or 'thiếu dữ liệu OpenAQ'}; {exc}")
                else:
                    rows, dataset = weather_hours(station, left, right)
                record_run(station, source, left, right, rows, "success", dataset=dataset)
                successes += 1
            except SourceError as exc:
                failures.append(str(exc))
                record_run(station, source, left, right, [], "error", str(exc))
                # Stop this source on error; unattempted tail is explicitly not marked fetched.
                break
            left = right
        status = "partial" if failures and successes else "error" if failures else "success"
        results.append({"source": source, "status": status, "errors": failures})
    statuses = [x["status"] for x in results]
    return {"status": "success" if all(s == "success" for s in statuses) else
            "error" if all(s == "error" for s in statuses) else "partial", "sources": results}


def fully_fetched(station_id, source, a, b):
    with connect() as db:
        ranges = db.execute("""SELECT range_start,range_end FROM fetch_run WHERE station_id=? AND source=?
            AND status='success' AND range_end>? AND range_start<? ORDER BY range_start""",
            (station_id, source, stamp(a), stamp(b))).fetchall()
    cursor = a
    for row in ranges:
        left, right = parse_time(row[0]), parse_time(row[1])
        if left > cursor:
            break
        cursor = max(cursor, right)
    return cursor >= b


def coverage_state_light(station_id, a, b):
    """Lightweight coverage check for station list - only checks if data exists, no aggregation."""
    with connect() as db:
        # Check each metric has at least one value in range
        metrics_found = 0
        for code, (mid, _, _) in METRICS.items():
            row = db.execute("""SELECT 1 FROM measurement m WHERE m.station_id=? AND m.metric_id=?
                AND m.observed_at>=? AND m.observed_at<? AND m.value IS NOT NULL LIMIT 1""",
                (station_id, mid, stamp(a), stamp(b))).fetchone()
            if row:
                metrics_found += 1
        if metrics_found == 0:
            return "missing_metric"
        if metrics_found < 3:
            return "incomplete"
        # Check if fully fetched for both sources
        openaq_done = fully_fetched(station_id, "openaq", a, b)
        openmeteo_done = fully_fetched(station_id, "openmeteo", a, b)
        if not (openaq_done and openmeteo_done):
            return "unknown"
        return "complete"


def hourly_points(a, b, observations):
    hours = {}
    current = a
    while current < b:
        timestamp = stamp(current)
        hours[timestamp] = {"time": timestamp, **dict.fromkeys(METRICS)}
        current += HOUR
    for observed_at, code, value in observations:
        if observed_at in hours:
            hours[observed_at][code] = value
    return list(hours.values())


def metric_statistics(points):
    expected_count = len(points)
    statistics = {}
    for code in METRICS:
        values = [point[code] for point in points if point[code] is not None]
        valid_count = len(values)
        statistics[code] = {
            "min": min(values) if values else None,
            "max": max(values) if values else None,
            "avg": sum(values) / valid_count if values else None,
            "valid_count": valid_count,
            "expected_count": expected_count,
            "coverage": round(100 * valid_count / expected_count, 2) if expected_count else None,
        }
    return statistics


def data_quality(statistics, fetched, expected_count):
    if not expected_count:
        return "no_hours"
    if not all(fetched.values()):
        return "unknown"
    counts = [metric["valid_count"] for metric in statistics.values()]
    if all(count == expected_count for count in counts):
        return "complete"
    if 0 in counts:
        return "missing_metric"
    return "incomplete"


def aggregate_points(points, tz, interval):
    groups = defaultdict(list)
    date_format = "%Y-%m-%d" if interval == "day" else "%Y-%m"
    for point in points:
        local = parse_time(point["time"]).astimezone(tz)
        groups[local.strftime(date_format)].append(point)
    grouped = []
    for key, group in groups.items():
        point = {"time": key, "expected_count": len(group), "valid_count": {}}
        for code in METRICS:
            values = [p[code] for p in group if p[code] is not None]
            point[code] = sum(values) / len(values) if values else None
            point["valid_count"][code] = len(values)
        grouped.append(point)
    return grouped


def series_service(station, a, b, tz, interval):
    with connect() as db:
        observations = db.execute("""SELECT m.observed_at,t.code,m.value FROM measurement m JOIN metric t ON t.id=m.metric_id
            WHERE m.station_id=? AND m.observed_at>=? AND m.observed_at<? ORDER BY observed_at""",
            (station["id"], stamp(a), stamp(b))).fetchall()
    points = hourly_points(a, b, observations)
    statistics = metric_statistics(points)
    fetched = {s: fully_fetched(station["id"], s, a, b) for s in ("openaq", "openmeteo")}
    coverage = data_quality(statistics, fetched, len(points))
    if interval != "hour":
        points = aggregate_points(points, tz, interval)
    return {"station": station, "interval": interval, "points": points, "statistics": statistics,
        "coverage_state": coverage, "fetched": fetched, "range_start": stamp(a), "range_end": stamp(b),
        "demo": DEMO, "units": {c: m[2] for c, m in METRICS.items()}}


# 5. AUTOMATIC HOURLY REFRESH (one selected station per running process)
def schedule_tick():
    with SCHEDULE_LOCK:
        sid, due = SCHEDULE["station_id"], SCHEDULE["next_run"]
    if sid is None or due is None or now() < parse_time(due):
        return
    if not WRITE_LOCK.acquire(False):
        return  # Retry on the next tick; never overlap a manual refresh.
    try:
        # Disabling or switching the station while waiting invalidates this tick.
        with SCHEDULE_LOCK:
            if SCHEDULE["station_id"] != sid or SCHEDULE["next_run"] != due:
                return
            SCHEDULE["next_run"] = stamp(now() + HOUR)
        try:
            station = get_station(sid)
            local_today = now().astimezone(ZoneInfo(station["timezone"])).date()
            a, b, _ = bounds(station, local_today - timedelta(days=1), local_today)
            result = refresh_service(station, a, b) if a < b else {"status": "no_hours"}
            status, error = result["status"], None
            if status in ("partial", "error"):
                error = "; ".join(f"{s['source']}: {', '.join(s['errors'])}" for s in result["sources"] if s["errors"])
        except Exception:
            status, error = "error", "Không thể cập nhật theo lịch; kiểm tra kết nối và cấu hình."
        with SCHEDULE_LOCK:
            if SCHEDULE["station_id"] == sid:
                SCHEDULE.update(last_run=stamp(now()), last_status=status, last_error=error)
    finally:
        WRITE_LOCK.release()


def schedule_worker():
    while not SCHEDULE_STOP.wait(10):
        schedule_tick()
