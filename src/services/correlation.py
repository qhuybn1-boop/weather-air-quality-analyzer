from __future__ import annotations

import math
from collections import Counter

from scipy.stats import pearsonr


RANGES = {"temp": (-100.0, 60.0), "rh": (0.0, 100.0), "pm25": (0.0, 1000.0)}


def level(r):
    if r is None:
        return "không xác định"
    absolute = abs(r)
    if absolute < 0.30:
        return "yếu"
    if absolute < 0.70:
        return "trung bình"
    return "mạnh"


def direction(r):
    if r is None:
        return "không xác định"
    if r > 0:
        return "thuận"
    if r < 0:
        return "nghịch"
    return "không tuyến tính"


def pearson_pair(points, x_code, y_code):
    pairs = [(p[x_code], p[y_code]) for p in points
             if p.get(x_code) is not None and p.get(y_code) is not None]
    n = len(pairs)
    if n < 3:
        return {"n": n, "r": None, "p_value": None, "r_squared": None,
                "level": "không xác định", "direction": "không xác định",
                "slope": None, "intercept": None, "insufficient_data": True}

    xs = [pair[0] for pair in pairs]
    ys = [pair[1] for pair in pairs]
    mean_x = sum(xs) / n
    mean_y = sum(ys) / n
    sxx = sum((x - mean_x) ** 2 for x in xs)
    if sxx == 0:
        return {"n": n, "r": None, "p_value": None, "r_squared": None,
                "level": "không xác định", "direction": "không xác định",
                "slope": None, "intercept": None, "insufficient_data": True,
                "reason": "Một biến không thay đổi trong khoảng mẫu."}

    result = pearsonr(xs, ys)
    r = float(result.statistic)
    p_value = float(result.pvalue)
    if not math.isfinite(r):
        r = None
    if r is None:
        return {"n": n, "r": None, "p_value": None, "r_squared": None,
                "level": "không xác định", "direction": "không xác định",
                "slope": None, "intercept": None, "insufficient_data": True}

    slope = sum((x - mean_x) * (y - mean_y) for x, y in pairs) / sxx
    intercept = mean_y - slope * mean_x
    return {"n": n, "r": round(r, 6), "p_value": round(p_value, 8),
            "r_squared": round(r * r, 6), "level": level(r), "direction": direction(r),
            "slope": round(slope, 6), "intercept": round(intercept, 6),
            "insufficient_data": n < 30}


def pm25_source(dataset, source):
    dataset = (dataset or "").lower()
    if "fallback" in dataset:
        return "mixed-openaq-open-meteo-fallback" if "mixed" in dataset else "open-meteo-air-quality-fallback"
    if source == "openaq":
        return "openaq"
    return "unknown"


def analyze(db, station_id, station_name, a, b):
    from .weather import stamp

    rows = db.execute("""
        SELECT m.observed_at, mt.code, m.value, f.source, f.dataset
        FROM measurement m
        JOIN metric mt ON mt.id = m.metric_id
        JOIN fetch_run f ON f.id = m.fetch_run_id
        WHERE m.station_id=? AND mt.code IN ('temp','rh','pm25')
          AND m.observed_at>=? AND m.observed_at<?
        ORDER BY m.observed_at
    """, (station_id, stamp(a), stamp(b))).fetchall()

    grouped = {}
    missing_counts = Counter()
    outlier_counts = Counter()
    for observed_at, code, value, source, dataset in rows:
        point = grouped.setdefault(observed_at, {"time": observed_at})
        low, high = RANGES[code]
        if value is None:
            missing_counts[code] += 1
            continue
        numeric = float(value)
        if not math.isfinite(numeric) or numeric < low or numeric > high:
            outlier_counts[code] += 1
            continue
        point[code] = numeric
        if code == "pm25":
            point["pm25_source"] = pm25_source(dataset, source)

    points = [point for point in grouped.values()
              if any(point.get(code) is not None for code in ("temp", "rh", "pm25"))]
    correlations = {
        "temp_pm25": pearson_pair(points, "temp", "pm25"),
        "rh_pm25": pearson_pair(points, "rh", "pm25"),
        "temp_rh": pearson_pair(points, "temp", "rh"),
    }
    source_counts = Counter(point.get("pm25_source", "unknown") for point in points
                            if point.get("pm25") is not None)
    max_n = max((item["n"] for item in correlations.values()), default=0)

    return {
        "station_id": station_id,
        "station_name": station_name,
        "n": max_n,
        "range_start": stamp(a),
        "range_end": stamp(b),
        "status": "ok" if max_n >= 3 else "insufficient_data",
        "message": None if max_n >= 3 else "Cần ít nhất 3 giờ có đủ dữ liệu cho từng cặp tương quan.",
        "correlations": correlations,
        "missing_counts": dict(missing_counts),
        "outlier_counts": dict(outlier_counts),
        "source_counts": dict(source_counts),
        "points": points[:5000],
    }
