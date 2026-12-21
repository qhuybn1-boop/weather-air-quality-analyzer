from __future__ import annotations
import hashlib
import json
import math
import shutil
import sqlite3
import uuid
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from .services import weather


FEATURED_TARGET = 50

FEATURED_CITIES = (
    # Đông Nam Á — 12
    {"region":"Đông Nam Á","name":"Hà Nội","country":"VN","lat":21.0278,"lon":105.8342,"timezone":"Asia/Bangkok"},
    {"region":"Đông Nam Á","name":"TP. Hồ Chí Minh","country":"VN","lat":10.8231,"lon":106.6297,"timezone":"Asia/Ho_Chi_Minh"},
    {"region":"Đông Nam Á","name":"Bangkok","country":"TH","lat":13.7563,"lon":100.5018,"timezone":"Asia/Bangkok"},
    {"region":"Đông Nam Á","name":"Singapore","country":"SG","lat":1.3521,"lon":103.8198,"timezone":"Asia/Singapore"},
    {"region":"Đông Nam Á","name":"Kuala Lumpur","country":"MY","lat":3.1390,"lon":101.6869,"timezone":"Asia/Kuala_Lumpur"},
    {"region":"Đông Nam Á","name":"Jakarta","country":"ID","lat":-6.2088,"lon":106.8456,"timezone":"Asia/Jakarta"},
    {"region":"Đông Nam Á","name":"Bali","country":"ID","lat":-8.6705,"lon":115.2126,"timezone":"Asia/Makassar"},
    {"region":"Đông Nam Á","name":"Manila","country":"PH","lat":14.5995,"lon":120.9842,"timezone":"Asia/Manila"},
    {"region":"Đông Nam Á","name":"Phnom Penh","country":"KH","lat":11.5564,"lon":104.9282,"timezone":"Asia/Phnom_Penh"},
    {"region":"Đông Nam Á","name":"Vientiane","country":"LA","lat":17.9757,"lon":102.6331,"timezone":"Asia/Vientiane"},
    {"region":"Đông Nam Á","name":"Yangon","country":"MM","lat":16.8409,"lon":96.1735,"timezone":"Asia/Yangon"},
    {"region":"Đông Nam Á","name":"Bandar Seri Begawan","country":"BN","lat":4.9031,"lon":114.9398,"timezone":"Asia/Brunei"},

    # Đông Bắc Á — 10
    {"region":"Đông Bắc Á","name":"Tokyo","country":"JP","lat":35.6762,"lon":139.6503,"timezone":"Asia/Tokyo"},
    {"region":"Đông Bắc Á","name":"Seoul","country":"KR","lat":37.5665,"lon":126.9780,"timezone":"Asia/Seoul"},
    {"region":"Đông Bắc Á","name":"Beijing","country":"CN","lat":39.9042,"lon":116.4074,"timezone":"Asia/Shanghai"},
    {"region":"Đông Bắc Á","name":"Shanghai","country":"CN","lat":31.2304,"lon":121.4737,"timezone":"Asia/Shanghai"},
    {"region":"Đông Bắc Á","name":"Taipei","country":"TW","lat":25.0330,"lon":121.5654,"timezone":"Asia/Taipei"},
    {"region":"Đông Bắc Á","name":"Hồng Kông","country":"HK","lat":22.3193,"lon":114.1694,"timezone":"Asia/Hong_Kong"},
    {"region":"Đông Bắc Á","name":"Osaka","country":"JP","lat":34.6937,"lon":135.5023,"timezone":"Asia/Tokyo"},
    {"region":"Đông Bắc Á","name":"Busan","country":"KR","lat":35.1796,"lon":129.0756,"timezone":"Asia/Seoul"},
    {"region":"Đông Bắc Á","name":"Đài Loan — Đài Trung","country":"TW","lat":24.1477,"lon":120.6736,"timezone":"Asia/Taipei"},
    {"region":"Đông Bắc Á","name":"Ma Cao","country":"MO","lat":22.1987,"lon":113.5439,"timezone":"Asia/Macau"},

    # Châu Âu — 10
    {"region":"Châu Âu","name":"London","country":"GB","lat":51.5074,"lon":-0.1278,"timezone":"Europe/London"},
    {"region":"Châu Âu","name":"Paris","country":"FR","lat":48.8566,"lon":2.3522,"timezone":"Europe/Paris"},
    {"region":"Châu Âu","name":"Berlin","country":"DE","lat":52.5200,"lon":13.4050,"timezone":"Europe/Berlin"},
    {"region":"Châu Âu","name":"Amsterdam","country":"NL","lat":52.3676,"lon":4.9041,"timezone":"Europe/Amsterdam"},
    {"region":"Châu Âu","name":"Madrid","country":"ES","lat":40.4168,"lon":-3.7038,"timezone":"Europe/Madrid"},
    {"region":"Châu Âu","name":"Rome","country":"IT","lat":41.9028,"lon":12.4964,"timezone":"Europe/Rome"},
    {"region":"Châu Âu","name":"Vienna","country":"AT","lat":48.2082,"lon":16.3738,"timezone":"Europe/Vienna"},
    {"region":"Châu Âu","name":"Athens","country":"GR","lat":37.9838,"lon":23.7275,"timezone":"Europe/Athens"},
    {"region":"Châu Âu","name":"Lisbon","country":"PT","lat":38.7223,"lon":-9.1393,"timezone":"Europe/Lisbon"},
    {"region":"Châu Âu","name":"Warsaw","country":"PL","lat":52.2297,"lon":21.0122,"timezone":"Europe/Warsaw"},

    # Bắc Mỹ — 10
    {"region":"Bắc Mỹ","name":"New York","country":"US","lat":40.7128,"lon":-74.0060,"timezone":"America/New_York"},
    {"region":"Bắc Mỹ","name":"Los Angeles","country":"US","lat":34.0522,"lon":-118.2437,"timezone":"America/Los_Angeles"},
    {"region":"Bắc Mỹ","name":"Chicago","country":"US","lat":41.8781,"lon":-87.6298,"timezone":"America/Chicago"},
    {"region":"Bắc Mỹ","name":"Toronto","country":"CA","lat":43.6532,"lon":-79.3832,"timezone":"America/Toronto"},
    {"region":"Bắc Mỹ","name":"Vancouver","country":"CA","lat":49.2827,"lon":-123.1207,"timezone":"America/Vancouver"},
    {"region":"Bắc Mỹ","name":"Mexico City","country":"MX","lat":19.4326,"lon":-99.1332,"timezone":"America/Mexico_City"},
    {"region":"Bắc Mỹ","name":"Miami","country":"US","lat":25.7617,"lon":-80.1918,"timezone":"America/New_York"},
    {"region":"Bắc Mỹ","name":"San Francisco","country":"US","lat":37.7749,"lon":-122.4194,"timezone":"America/Los_Angeles"},
    {"region":"Bắc Mỹ","name":"Seattle","country":"US","lat":47.6062,"lon":-122.3321,"timezone":"America/Los_Angeles"},
    {"region":"Bắc Mỹ","name":"Montréal","country":"CA","lat":45.5019,"lon":-73.5674,"timezone":"America/Toronto"},

    # Khu vực còn lại — 8
    {"region":"Khu vực khác","name":"Dubai","country":"AE","lat":25.2048,"lon":55.2708,"timezone":"Asia/Dubai"},
    {"region":"Khu vực khác","name":"Mumbai","country":"IN","lat":19.0760,"lon":72.8777,"timezone":"Asia/Kolkata"},
    {"region":"Khu vực khác","name":"Cairo","country":"EG","lat":30.0444,"lon":31.2357,"timezone":"Africa/Cairo"},
    {"region":"Khu vực khác","name":"Sydney","country":"AU","lat":-33.8688,"lon":151.2093,"timezone":"Australia/Sydney"},
    {"region":"Khu vực khác","name":"Melbourne","country":"AU","lat":-37.8136,"lon":144.9631,"timezone":"Australia/Melbourne"},
    {"region":"Khu vực khác","name":"São Paulo","country":"BR","lat":-23.5505,"lon":-46.6333,"timezone":"America/Sao_Paulo"},
    {"region":"Khu vực khác","name":"Buenos Aires","country":"AR","lat":-34.6037,"lon":-58.3816,"timezone":"America/Argentina/Buenos_Aires"},
    {"region":"Khu vực khác","name":"Cape Town","country":"ZA","lat":-33.9249,"lon":18.4241,"timezone":"Africa/Johannesburg"},
)

assert len(FEATURED_CITIES) == FEATURED_TARGET


def haversine_km(lat1, lon1, lat2, lon2):
    radius = 6371.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    return 2 * radius * math.asin(math.sqrt(a))


def coverage_score(station_id):
    with weather.connect() as db:
        row = db.execute("""SELECT COUNT(*) FROM measurement
            WHERE station_id=? AND value IS NOT NULL""", (station_id,)).fetchone()
    return min(1.0, (row[0] if row else 0) / 100.0)


def backup_database():
    backup_dir = weather.ROOT / ".runtime" / "backups"
    backup_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup_path = backup_dir / f"weather-pre-catalog50-{stamp}-{uuid.uuid4().hex[:8]}.db"
    source = sqlite3.connect(str(weather.DB_PATH), timeout=30)
    target = sqlite3.connect(str(backup_path), timeout=30)
    try:
        source.backup(target)
    finally:
        target.close()
        source.close()
    if not backup_path.exists() or backup_path.stat().st_size == 0:
        raise RuntimeError("Không thể tạo backup SQLite trước khi thu gọn catalog.")
    return str(backup_path)


def rebuild_featured_catalog():
    if weather.DEMO:
        weather.seed_demo()
        return {"status":"success","demo":True,"selected":3,"target":3}

    snapshot_id = uuid.uuid4().hex
    selected = []
    used_location_ids = set()

    with weather.connect() as db:
        imported = [dict(row) for row in db.execute(
            "SELECT * FROM station WHERE is_active=1 AND sensor_id IS NOT NULL ORDER BY openaq_location_id")]

    for rank, city in enumerate(FEATURED_CITIES, start=1):
        candidates = []
        for station in imported:
            try:
                location_id = int(station["openaq_location_id"])
                if location_id < 0 or location_id in used_location_ids:
                    continue
                if (station.get("country") or "").upper() != city["country"]:
                    continue
                ZoneInfo(station["timezone"])
                distance = haversine_km(city["lat"], city["lon"],
                                        float(station["latitude"]), float(station["longitude"]))
            except (KeyError, TypeError, ValueError, ZoneInfoNotFoundError):
                continue
            if distance > 250:
                continue
            score = 35.0 + (55.0 * coverage_score(station["id"])) + max(0.0, 20.0 - distance / 5.0)
            candidates.append((distance, location_id, round(score, 2), station))

        if candidates:
            candidates.sort(key=lambda row: (-row[2], row[0], row[1]))
            distance, location_id, score, station = candidates[0]
            used_location_ids.add(location_id)
            selected.append({
                "location_id": location_id,
                "name": station["name"],
                "locality": station.get("locality") or city["name"],
                "country": station.get("country") or city["country"],
                "lat": station["latitude"],
                "lon": station["longitude"],
                "timezone": station["timezone"],
                "sensor_id": station["sensor_id"],
                "provider": station.get("provider") or "",
                "license": station.get("license") or "",
                "city_name": city["name"],
                "region": city["region"],
                "catalog_source": "openaq",
                "rank": rank,
                "score": score,
            })
        else:
            digest = int(hashlib.sha1(city["name"].encode("utf-8")).hexdigest()[:12], 16)
            fallback_id = -(1000000 + digest % 9000000)
            selected.append({
                "location_id": fallback_id,
                "name": city["name"],
                "locality": city["name"],
                "country": city["country"],
                "lat": city["lat"],
                "lon": city["lon"],
                "timezone": city["timezone"],
                "sensor_id": None,
                "provider": "Open-Meteo Air Quality",
                "license": "Open-Meteo license",
                "city_name": city["name"],
                "region": city["region"],
                "catalog_source": "open-meteo-air-quality-fallback",
                "rank": rank,
                "score": 10.0,
            })

    selected = selected[:FEATURED_TARGET]
    if len(selected) == 0:
        raise weather.SourceError("Không tạo được catalog tối đa 50 trạm.")

    backup_path = backup_database()

    with weather.connect() as db:
        db.execute("BEGIN IMMEDIATE")
        try:
            db.execute("""INSERT INTO catalog_snapshot
                (id,target_count,selected_count,status,backup_path,created_at,completed_at,result_json)
                VALUES(?,?,?,?,?,?,?,?)""",
                (snapshot_id, FEATURED_TARGET, len(selected), "building", backup_path,
                 weather.stamp(weather.now()), None, json.dumps({"selected": len(selected)}, ensure_ascii=False)))

            db.execute("""UPDATE station SET is_representative=0,catalog_snapshot_id=NULL,
                        representative_rank=NULL,ranking_score=NULL,is_active=0,deactivated_at=?""",
                       (weather.stamp(weather.now()),))

            kept_ids = []
            for item in selected:
                weather.save_station(item["location_id"], item["name"], item["locality"], item["country"],
                    item["lat"], item["lon"], item["timezone"], item["sensor_id"],
                    item["provider"], item["license"], db=db)
                row = db.execute("SELECT id FROM station WHERE openaq_location_id=?",
                                 (item["location_id"],)).fetchone()
                station_id = row["id"]
                kept_ids.append(station_id)
                db.execute("""UPDATE station SET city_name=?,utc_bucket=?,region=?,catalog_source=?,
                    is_representative=1,representative_rank=?,ranking_score=?,is_active=1,
                    dedupe_key=?,catalog_snapshot_id=?,selected_at=?,deactivated_at=NULL
                    WHERE id=?""",
                    (item["city_name"], item["timezone"], item["region"], item["catalog_source"],
                     item["rank"], item["score"], f'{item["country"]}:{item["city_name"]}'.casefold(),
                     snapshot_id, weather.stamp(weather.now()), station_id))

            placeholders = ",".join("?" for _ in kept_ids)
            db.execute(f"DELETE FROM measurement WHERE station_id NOT IN ({placeholders})", kept_ids)
            db.execute(f"DELETE FROM fetch_run WHERE station_id NOT IN ({placeholders})", kept_ids)
            db.execute(f"DELETE FROM station WHERE id NOT IN ({placeholders})", kept_ids)
            db.execute("""UPDATE catalog_snapshot SET status='completed',completed_at=?,result_json=?
                        WHERE id=?""",
                       (weather.stamp(weather.now()), json.dumps({
                           "selected": len(selected), "backup": backup_path,
                           "openaq": sum(x["catalog_source"] == "openaq" for x in selected),
                           "fallback": sum(x["catalog_source"] != "openaq" for x in selected),
                       }, ensure_ascii=False), snapshot_id))
            db.commit()
        except Exception as exc:
            db.rollback()
            try:
                db.execute("""UPDATE catalog_snapshot SET status='failed',completed_at=?,error_message=?
                            WHERE id=?""", (weather.stamp(weather.now()), str(exc), snapshot_id))
                db.commit()
            except Exception:
                pass
            raise

    try:
        with sqlite3.connect(str(weather.DB_PATH), timeout=30) as db:
            db.execute("VACUUM")
    except Exception:
        pass

    return {
        "status":"success", "snapshot_id":snapshot_id, "backup":backup_path,
        "selected":len(selected), "target":FEATURED_TARGET,
        "openaq":sum(x["catalog_source"] == "openaq" for x in selected),
        "fallback":sum(x["catalog_source"] != "openaq" for x in selected),
    }
