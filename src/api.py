from __future__ import annotations

import os
import sqlite3
import threading
from contextlib import asynccontextmanager
from datetime import date
from pathlib import Path
from zoneinfo import ZoneInfoNotFoundError

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, Field

from .services import weather
from .services.correlation import analyze as analyze_correlation
from .featured_catalog import rebuild_featured_catalog

SOURCE_DIR = Path(__file__).resolve().parent


@asynccontextmanager
async def lifespan(app):
    weather.init_db()
    if weather.DEMO:
        weather.seed_demo()
    weather.SCHEDULE_STOP.clear()
    worker = threading.Thread(target=weather.schedule_worker, daemon=True, name="hourly-refresh")
    worker.start()
    try:
        yield
    finally:
        weather.SCHEDULE_STOP.set()
        with weather.SCHEDULE_LOCK:
            weather.SCHEDULE.update(station_id=None, next_run=None, last_run=None, last_status=None, last_error=None)


app = FastAPI(title="Weather & Air", version="0.1.0", lifespan=lifespan)
app.add_middleware(
    TrustedHostMiddleware,
    allowed_hosts=[
        "127.0.0.1",
        "localhost",
        "testserver",
        "weather-air-quality-analyzer-1.onrender.com",
    ],
)


@app.middleware("http")
async def local_only(request: Request, call_next):
    if request.method == "POST" and request.headers.get("origin") not in (None, "http://127.0.0.1:8000", "http://localhost:8000"):
        return JSONResponse({"error": "Origin không được phép."}, status_code=403)
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Cache-Control"] = "no-store"
    return response


@app.exception_handler(HTTPException)
async def known_error(request, exc):
    return JSONResponse({"error": exc.detail}, status_code=exc.status_code)


@app.exception_handler(RequestValidationError)
async def validation_error(request, exc):
    return JSONResponse({"error": "Tham số không hợp lệ; kiểm tra ID, ngày, trang và chế độ xem."}, status_code=422)


@app.exception_handler(Exception)
async def unexpected_error(request, exc):
    return JSONResponse({"error": "Lỗi xử lý/lưu trữ nội bộ. Không hoàn tất tác vụ; dữ liệu đã commit vẫn được giữ."}, status_code=500)


@app.get("/")
def home():
    return FileResponse(SOURCE_DIR / "components" / "dashboard.html")


@app.get("/assets/dashboard.css", include_in_schema=False)
def dashboard_css():
    return FileResponse(SOURCE_DIR / "components" / "dashboard.css", media_type="text/css")


@app.get("/assets/city-at-dusk.jpg", include_in_schema=False)
def dashboard_image():
    return FileResponse(SOURCE_DIR / "components" / "city-at-dusk.jpg", media_type="image/jpeg")


@app.get("/assets/main.js", include_in_schema=False)
def dashboard_script():
    return FileResponse(SOURCE_DIR / "main.js", media_type="text/javascript")


@app.get("/api/health")
def health():
    load_dotenv(weather.ROOT / ".env", override=True)
    return {"status": "ok", "mode": "demo" if weather.DEMO else "live", "key_configured": bool(os.getenv("OPENAQ_API_KEY", "").strip()),
        "today_utc": weather.now().date().isoformat(), "latest_policy": "latest valid stored hour"}


class CatalogRequest(BaseModel):
    iso: str = Field(default="VN", pattern="^[A-Z]{2}$")
    page: int = Field(default=1, ge=1, le=10000)


@app.post("/api/catalog")
def catalog(body: CatalogRequest):
    if not weather.WRITE_LOCK.acquire(False):
        raise HTTPException(409, "Đang cập nhật; chờ tác vụ hiện tại kết thúc.")
    try:
        if weather.DEMO:
            weather.seed_demo()
            return {"imported": 3, "page": 1, "has_more": False, "demo": True}
        try:
            result = weather.request_json("https://api.openaq.org/v3/locations",
                {"iso": body.iso, "parameters_id": 2, "limit": 100, "page": body.page, "order_by": "id", "sort_order": "asc"}, True)
        except weather.SourceError as exc:
            raise HTTPException(502, str(exc))
        items = result.get("results")
        if not isinstance(items, list):
            raise HTTPException(502, "Danh mục nguồn không hợp lệ.")
        imported, skipped = 0, 0
        for item in items:
            try:
                candidates = sorted(s["id"] for s in item.get("sensors", [])
                    if s.get("parameter", {}).get("name") == "pm25")
                if not candidates:
                    skipped += 1; continue
                coords = item["coordinates"]
                weather.save_station(item["id"], item["name"] or str(item["id"]), item.get("locality"),
                    item["country"]["code"], coords["latitude"], coords["longitude"], item["timezone"],
                    candidates[0], (item.get("provider") or {}).get("name", ""),
                    "; ".join(x.get("name", "") for x in (item.get("licenses") or [])))
                imported += 1
            except (KeyError, TypeError, ValueError, ZoneInfoNotFoundError):
                skipped += 1
        return {"imported": imported, "skipped": skipped, "page": body.page, "has_more": len(items) == 100,
            "note": "Danh mục cục bộ, chưa phải toàn thế giới. Sensor PM2.5 ID nhỏ nhất được chọn và giữ cố định."}
    finally:
        weather.WRITE_LOCK.release()


@app.get("/api/stations")
def stations(q: str = "", timezone_name: str = "", featured_only: bool = True,
             page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100),
             start_date: date | None = None, end_date: date | None = None):
    with weather.connect() as db:
        all_rows = [dict(r) for r in db.execute("SELECT * FROM station ORDER BY name")]
    if featured_only:
        rows = [r for r in all_rows if r.get("is_representative") == 1 and r.get("is_active") == 1]
    else:
        rows = all_rows
    zones = sorted(set(r["timezone"] for r in rows if r.get("timezone")))
    rows = [r for r in rows if (not timezone_name or r["timezone"] == timezone_name) and
            q.casefold() in " ".join(str(r.get(k) or "") for k in
            ("name", "locality", "country", "city_name")).casefold()]
    if featured_only:
        rows.sort(key=lambda r: (r.get("utc_bucket") or "", r.get("representative_rank") or 999,
                                 r.get("city_name") or r["name"] or ""))
    items = rows[(page-1)*page_size:page*page_size]
    if (start_date is None) != (end_date is None):
        raise HTTPException(422, "Cần cả ngày đầu và ngày cuối.")
    # Validate date range consistency with /api/series
    if start_date is not None:
        try:
            # Use a dummy station to validate the date range bounds
            dummy_station = {"timezone": "UTC", "latitude": 0, "longitude": 0}
            weather.bounds(dummy_station, start_date, end_date)
        except HTTPException as exc:
            raise HTTPException(exc.status_code, exc.detail)
    for item in items:
        item["coverage_state"] = "unknown"
        if start_date is not None:
            try:
                a,b,tz = weather.bounds(item,start_date,end_date)
                # Lightweight coverage check for list view - no heavy aggregation
                item["coverage_state"] = weather.coverage_state_light(item["id"], a, b)
            except HTTPException:
                # Local today can differ by timezone; leave that station unclassified.
                pass
    return {"items": items, "total": len(rows), "page": page, "timezones": zones,
            "utc_buckets": sorted(set(r.get("utc_bucket") for r in rows if r.get("utc_bucket"))),
            "featured_only": featured_only, "demo": weather.DEMO}


@app.get("/api/locations/{location_id}")
def get_location(location_id: int):
    station = weather.get_station(location_id)
    return station


class RefreshRequest(BaseModel):
    station_id: int = Field(gt=0)
    start_date: date
    end_date: date


class ScheduleRequest(BaseModel):
    station_id: int | None = Field(default=None, gt=0)


@app.get("/api/schedule")
def get_schedule():
    with weather.SCHEDULE_LOCK:
        return dict(weather.SCHEDULE)


@app.post("/api/schedule")
def set_schedule(body: ScheduleRequest):
    if body.station_id is not None:
        weather.get_station(body.station_id)
    with weather.SCHEDULE_LOCK:
        weather.SCHEDULE.update(station_id=body.station_id,
                        next_run=weather.stamp(weather.now() + weather.HOUR) if body.station_id is not None else None,
                        last_run=None, last_status=None, last_error=None)
        return dict(weather.SCHEDULE)


@app.post("/refresh")
@app.post("/api/refresh")
def refresh(body: RefreshRequest):
    station = weather.get_station(body.station_id)
    a, b, _ = weather.bounds(station, body.start_date, body.end_date)
    if a == b:
        raise HTTPException(422, "Chưa có giờ hoàn tất trong khoảng này.")
    if not weather.WRITE_LOCK.acquire(False):
        raise HTTPException(409, "Đang cập nhật; không gửi yêu cầu lặp.")
    try:
        return weather.refresh_service(station, a, b)
    finally:
        weather.WRITE_LOCK.release()


@app.get("/series")
@app.get("/api/series")
def series(station_id: int, start_date: date, end_date: date, interval: str = Query("hour", pattern="^(hour|day|month)$")):
    station = weather.get_station(station_id)
    a,b,tz = weather.bounds(station, start_date, end_date)
    return weather.series_service(station,a,b,tz,interval)


@app.get("/api/latest")
def latest(station_id: int):
    weather.get_station(station_id)
    result = {}
    with weather.connect() as db:
        for code, (mid, _, unit) in weather.METRICS.items():
            row = db.execute("""SELECT m.value,m.observed_at,f.source,f.fetched_at,f.sensor_id,f.dataset
                FROM measurement m JOIN fetch_run f ON f.id=m.fetch_run_id
                WHERE m.station_id=? AND m.metric_id=? AND m.value IS NOT NULL ORDER BY m.observed_at DESC LIMIT 1""",
                (station_id,mid)).fetchone()
            result[code] = {**(dict(row) if row else {"value": None, "observed_at": None}), "unit": unit}
    return {"metrics": result, "policy": "Giá trị hợp lệ mới nhất đã lưu; không phải dữ liệu hiện tại trực tiếp."}


@app.get("/api/runs")
def runs(station_id: int):
    weather.get_station(station_id)
    with weather.connect() as db:
        # Prioritize errors and recent runs: fetch errors first (by fetched_at desc), then recent successes
        return {"items": [dict(r) for r in db.execute("""
            SELECT * FROM fetch_run WHERE station_id=?
            ORDER BY CASE WHEN status='error' THEN 0 ELSE 1 END, fetched_at DESC
            LIMIT 50
        """, (station_id,))]}


@app.post("/api/catalog/rebuild-featured")
def rebuild_featured():
    if not weather.WRITE_LOCK.acquire(False):
        raise HTTPException(409, "Đang cập nhật danh mục; chờ tác vụ hiện tại kết thúc.")
    try:
        if weather.DEMO:
            return rebuild_featured_catalog()
        try:
            return rebuild_featured_catalog()
        except (weather.SourceError, RuntimeError, sqlite3.Error) as exc:
            raise HTTPException(502, str(exc))
    finally:
        weather.WRITE_LOCK.release()


@app.get("/api/correlation/{station_id}")
def correlation(station_id: int, start_date: date | None = None, end_date: date | None = None):
    station = weather.get_station(station_id)
    a, b, tz = weather.bounds(station, start_date, end_date)
    return analyze_correlation(station, a, b, tz)


@app.get("/api/correlation")
def correlation(station_id: int, start_date: date, end_date: date):
    station = weather.get_station(station_id)
    a, b, _ = weather.bounds(station, start_date, end_date)
    with weather.connect() as db:
        return analyze_correlation(db, station_id, station["name"], a, b)
