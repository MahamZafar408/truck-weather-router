"""Orchestrates routing -> checkpoint sampling -> weather -> risk -> recommendation."""
from __future__ import annotations

import math
from datetime import datetime, timedelta, timezone

from . import osrm, risk, weather
from .geo import METERS_PER_MILE, cumulative_m, decimate, point_at

MAX_FORECAST_DAYS = 15
HEAT_HOURS = 48


class PlanError(Exception):
    def __init__(self, message: str, status: int = 400):
        super().__init__(message)
        self.status = status


# ---------------------------------------------------------------- sampling
def sample_checkpoints(coords, distance_m: float, interval_miles: float) -> tuple[list[dict], list[tuple[float, float]]]:
    """Checkpoints every `interval_miles` (plus origin and destination).

    `coords` are decimated for speed; distances are rescaled so the total
    matches the routing engine's reported distance.
    Returns (checkpoints, geometry used for geom_idx).
    """
    geom = decimate(coords)
    cum = cumulative_m(geom)
    scale = distance_m / cum[-1] if cum[-1] else 1.0
    cum_scaled = [c * scale for c in cum]
    total_miles = distance_m / METERS_PER_MILE

    miles = [0.0]
    m = interval_miles
    while m < total_miles - 0.5:
        miles.append(m)
        m += interval_miles
    if len(miles) > 1 and total_miles - miles[-1] < interval_miles * 0.25:
        miles.pop()  # avoid a near-duplicate checkpoint right before the destination
    miles.append(total_miles)

    checkpoints = []
    for i, mile in enumerate(miles):
        lat, lon, idx = point_at(geom, cum_scaled, mile * METERS_PER_MILE)
        # Each checkpoint "owns" half of the gap on either side, so segment miles sum to the route length.
        prev_gap = (mile - miles[i - 1]) / 2 if i > 0 else 0.0
        next_gap = (miles[i + 1] - mile) / 2 if i < len(miles) - 1 else 0.0
        checkpoints.append(
            {
                "index": i,
                "lat": lat,
                "lon": lon,
                "mile": mile,
                "fraction": mile / total_miles if total_miles else 0.0,
                "geom_idx": idx,
                "segment_miles": prev_gap + next_gap,
            }
        )
    return checkpoints, geom


# ---------------------------------------------------------------- metrics
def route_metrics(checkpoints: list[dict], distance_miles: float, duration_h: float) -> dict:
    by_level = [0.0] * 5
    weighted = 0.0
    worst = checkpoints[0]
    for cp in checkpoints:
        lvl = cp["risk"]["level"]
        by_level[lvl] += cp["segment_miles"]
        weighted += lvl * cp["segment_miles"]
        if lvl > worst["risk"]["level"]:
            worst = cp
    total = sum(by_level) or 1.0
    return {
        "distance_miles": round(distance_miles, 1),
        "duration_hours": round(duration_h, 2),
        "miles_by_level": {k: round(v, 1) for k, v in zip(risk.LEVEL_KEYS, by_level)},
        "no_travel_miles": round(by_level[risk.NO_TRAVEL], 1),
        "severe_miles": round(by_level[risk.SEVERE], 1),
        "high_miles": round(by_level[risk.HIGH], 1),
        "avg_risk": round(weighted / total, 3),  # mile-weighted, 0 (low) to 4 (no travel)
        "max_level": worst["risk"]["level"],
        "blocked": by_level[risk.NO_TRAVEL] > 0,
        "worst_mile": round(worst["mile"], 1),
    }


def recommend(routes: list[dict]) -> dict:
    """Pick the best route.

    Routes that hit a No Travel checkpoint are only considered if every route does.
    Then we compare, in order: severe miles, high miles, average risk, travel time -
    exactly the priority list in the brief. Mile counts are bucketed to 2-mile
    bins and avg risk to 0.05 so trivial differences don't override a much shorter trip.
    """
    candidates = [r for r in routes if not r["metrics"]["blocked"]]
    all_blocked = not candidates
    if all_blocked:
        candidates = routes

    def key(r):
        m = r["metrics"]
        return (
            round(m["no_travel_miles"] / 2),
            round(m["severe_miles"] / 2),
            round(m["high_miles"] / 2),
            round(m["avg_risk"] / 0.05),
            m["duration_hours"],
        )

    ranked = sorted(candidates, key=key)
    best = ranked[0]
    fastest = min(routes, key=lambda r: r["metrics"]["duration_hours"])

    warnings = []
    if all_blocked:
        warnings.append(
            "Every route has at least one No Travel checkpoint. The least-bad route is shown, but travel is not advised at this time or load."
        )
        reason = "Least No Travel and Severe exposure of three blocked options."
    elif best["id"] == fastest["id"]:
        reason = "Fastest route and also the lowest weather exposure."
    else:
        fm, bm = fastest["metrics"], best["metrics"]
        parts = []
        sev_diff = fm["severe_miles"] - bm["severe_miles"]
        high_diff = fm["high_miles"] - bm["high_miles"]
        if fm["blocked"]:
            parts.append("avoids a No Travel segment on the fastest route")
        if sev_diff > 0:
            parts.append(f"{sev_diff:.0f} fewer Severe miles")
        if high_diff > 0:
            parts.append(f"{high_diff:.0f} fewer High miles")
        if not parts:
            parts.append("a lower average weather risk")
        extra_min = round((bm["duration_hours"] - fm["duration_hours"]) * 60)
        cost = f"{extra_min} min longer" if extra_min > 0 else "no slower"
        reason = f"Compared with the fastest route: {', '.join(parts)} for {cost}."

    for r in routes:
        r["rank"] = (ranked.index(r) + 1) if r in ranked else len(routes)
    return {"route_id": best["id"], "reason": reason, "warnings": warnings}


# ---------------------------------------------------------------- main
def plan(origin: dict, destination: dict, departure: datetime, load_lbs: float, interval_miles: int) -> dict:
    now = datetime.now(timezone.utc)
    if departure < now - timedelta(hours=24):
        raise PlanError("Departure time is too far in the past for forecast data.")
    if departure > now + timedelta(days=MAX_FORECAST_DAYS - 2):
        raise PlanError(f"Departure must be within the next {MAX_FORECAST_DAYS - 2} days (forecast limit).")

    try:
        raw_routes = osrm.get_routes((origin["lat"], origin["lon"]), (destination["lat"], destination["lon"]))
    except osrm.RoutingError as exc:
        raise PlanError(str(exc), 502) from exc
    if not raw_routes:
        raise PlanError("No drivable route found between those places.", 404)

    longest_h = max(r.duration_s for r in raw_routes) / 3600
    hours = max(HEAT_HOURS, math.ceil(longest_h) + 1)
    if departure + timedelta(hours=hours) > now + timedelta(days=MAX_FORECAST_DAYS):
        raise PlanError("This trip would run past the 15-day forecast horizon. Choose an earlier departure.")

    start_hour = departure.replace(minute=0, second=0, microsecond=0)
    routes_out, geoms = [], []
    for i, raw in enumerate(raw_routes):
        cps, geom = sample_checkpoints(raw.coords, raw.distance_m, interval_miles)
        routes_out.append({"raw": raw, "cps": cps})
        geoms.append(geom)

    keys = [weather.grid_key(cp["lat"], cp["lon"]) for r in routes_out for cp in r["cps"]]
    try:
        wx = weather.fetch_hourly(keys, start_hour, hours)
    except weather.WeatherError as exc:
        raise PlanError(str(exc), 502) from exc

    heat_points: dict = {}
    out_routes = []
    for i, (entry, geom) in enumerate(zip(routes_out, geoms)):
        raw: osrm.RawRoute = entry["raw"]
        miles = raw.distance_m / METERS_PER_MILE
        for cp in entry["cps"]:
            key = weather.grid_key(cp["lat"], cp["lon"])
            series = wx[key]
            eta = departure + timedelta(seconds=raw.duration_s * cp["fraction"])
            h = min(max(round((eta - start_hour).total_seconds() / 3600), 0), hours)
            w, rn, sn = series["wind"][h], series["rain"][h], series["snow"][h]
            cp["eta"] = eta.isoformat()
            cp["weather"] = {"wind_mph": round(w, 1), "rain_in_hr": round(rn, 3), "snow_in_hr": round(sn, 3)}
            cp["risk"] = risk.assess(w, rn, sn, load_lbs)
            cp["lat"], cp["lon"] = round(cp["lat"], 5), round(cp["lon"], 5)
            cp["mile"] = round(cp["mile"], 1)
            cp["segment_miles"] = round(cp["segment_miles"], 2)
            del cp["fraction"]

            if key not in heat_points:
                levels = [
                    risk.assess(series["wind"][t], series["rain"][t], series["snow"][t], load_lbs)["level"]
                    for t in range(HEAT_HOURS + 1)
                ]
                heat_points[key] = {
                    "lat": cp["lat"],
                    "lon": cp["lon"],
                    "levels": levels,
                    "wind": [round(v, 1) for v in series["wind"][: HEAT_HOURS + 1]],
                    "rain": [round(v, 2) for v in series["rain"][: HEAT_HOURS + 1]],
                    "snow": [round(v, 2) for v in series["snow"][: HEAT_HOURS + 1]],
                }

        duration_h = raw.duration_s / 3600
        metrics = route_metrics(entry["cps"], miles, duration_h)
        out_routes.append(
            {
                "id": f"route-{i + 1}",
                "label": f"Route {chr(65 + i)}",
                "summary": raw.summary,
                "arrival": (departure + timedelta(seconds=raw.duration_s)).isoformat(),
                "geometry": [[round(lat, 5), round(lon, 5)] for lat, lon in geom],
                "checkpoints": entry["cps"],
                "metrics": metrics,
            }
        )

    recommendation = recommend(out_routes)
    for r in out_routes:
        r["recommended"] = r["id"] == recommendation["route_id"]

    return {
        "departure": departure.isoformat(),
        "load_lbs": load_lbs,
        "interval_miles": interval_miles,
        "routes": out_routes,
        "recommendation": recommendation,
        "heat": {"hours": HEAT_HOURS, "points": list(heat_points.values())},
        "notes": [] if len(out_routes) == 3 else [f"Only {len(out_routes)} distinct route(s) exist for this trip."],
    }
