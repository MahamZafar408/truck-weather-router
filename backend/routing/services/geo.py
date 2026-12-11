"""Small geometry helpers (no external dependencies)."""
from __future__ import annotations

import math
from bisect import bisect_right

EARTH_RADIUS_M = 6_371_008.8
METERS_PER_MILE = 1609.344


def haversine_m(a: tuple[float, float], b: tuple[float, float]) -> float:
    lat1, lon1, lat2, lon2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    dlat, dlon = lat2 - lat1, lon2 - lon1
    h = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
    return 2 * EARTH_RADIUS_M * math.asin(math.sqrt(h))


def bearing_deg(a: tuple[float, float], b: tuple[float, float]) -> float:
    lat1, lat2 = math.radians(a[0]), math.radians(b[0])
    dlon = math.radians(b[1] - a[1])
    x = math.sin(dlon) * math.cos(lat2)
    y = math.cos(lat1) * math.sin(lat2) - math.sin(lat1) * math.cos(lat2) * math.cos(dlon)
    return (math.degrees(math.atan2(x, y)) + 360) % 360


def destination_point(origin: tuple[float, float], bearing: float, dist_m: float) -> tuple[float, float]:
    lat1, lon1 = math.radians(origin[0]), math.radians(origin[1])
    brg = math.radians(bearing)
    ang = dist_m / EARTH_RADIUS_M
    lat2 = math.asin(math.sin(lat1) * math.cos(ang) + math.cos(lat1) * math.sin(ang) * math.cos(brg))
    lon2 = lon1 + math.atan2(
        math.sin(brg) * math.sin(ang) * math.cos(lat1), math.cos(ang) - math.sin(lat1) * math.sin(lat2)
    )
    return math.degrees(lat2), (math.degrees(lon2) + 540) % 360 - 180


def cumulative_m(coords: list[tuple[float, float]]) -> list[float]:
    out = [0.0]
    for prev, cur in zip(coords, coords[1:]):
        out.append(out[-1] + haversine_m(prev, cur))
    return out


def decimate(coords: list[tuple[float, float]], min_gap_m: float = 200.0) -> list[tuple[float, float]]:
    """Drop vertices closer than min_gap_m to the previous kept vertex (keeps first and last)."""
    if len(coords) <= 2:
        return coords
    kept = [coords[0]]
    for pt in coords[1:-1]:
        if haversine_m(kept[-1], pt) >= min_gap_m:
            kept.append(pt)
    kept.append(coords[-1])
    return kept


def point_at(coords: list[tuple[float, float]], cum: list[float], target_m: float) -> tuple[float, float, int]:
    """Interpolate the point `target_m` along the line. Returns (lat, lon, index of vertex at/before it)."""
    if target_m <= 0:
        return coords[0][0], coords[0][1], 0
    if target_m >= cum[-1]:
        return coords[-1][0], coords[-1][1], len(coords) - 1
    i = bisect_right(cum, target_m) - 1
    seg = cum[i + 1] - cum[i]
    t = 0.0 if seg == 0 else (target_m - cum[i]) / seg
    lat = coords[i][0] + (coords[i + 1][0] - coords[i][0]) * t
    lon = coords[i][1] + (coords[i + 1][1] - coords[i][1]) * t
    return lat, lon, i
