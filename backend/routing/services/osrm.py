"""Route generation using OSRM (free, no API key).

OSRM returns up to 3 alternatives. If fewer than 3 come back (common on short
or simple corridors) we synthesise extra options by routing through a via-point
pushed sideways from the middle of the main route, and drop near-duplicates.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import requests
from django.conf import settings

from .geo import bearing_deg, cumulative_m, destination_point, point_at


class RoutingError(Exception):
    pass


@dataclass
class RawRoute:
    coords: list[tuple[float, float]]  # (lat, lon)
    distance_m: float
    duration_s: float
    summary: str = ""
    cells: set = field(default_factory=set, repr=False)


def _summary_from_steps(legs: list[dict]) -> str:
    """'via I 80 / I 76' = the 3 roads that carry the most distance, in travel order."""
    dist: dict[str, float] = {}
    order: list[str] = []
    for leg in legs:
        for step in leg.get("steps", []):
            label = (step.get("ref") or step.get("name") or "").split(";")[0].strip()
            if not label:
                continue
            if label not in dist:
                order.append(label)
            dist[label] = dist.get(label, 0.0) + step.get("distance", 0.0)
    top = sorted(dist, key=dist.get, reverse=True)[:3]
    top = [name for name in order if name in top]
    return "via " + " / ".join(top) if top else "Local roads"


def _cells(coords: list[tuple[float, float]]) -> set:
    step = max(1, len(coords) // 120)
    return {(round(lat / 0.03), round(lon / 0.03)) for lat, lon in coords[::step]}


def _ors_summary(segments: list[dict]) -> str:
    legs = [{"steps": seg.get("steps", [])} for seg in segments]
    return _summary_from_steps(legs)


def _request_ors(points: list[tuple[float, float]], alternatives: bool) -> list[RawRoute]:
    """OpenRouteService truck (driving-hgv) routing. Used when ORS_API_KEY is set."""
    body = {"coordinates": [[lon, lat] for lat, lon in points], "instructions": True}
    if alternatives:
        body["alternative_routes"] = {"target_count": 3, "share_factor": 0.6, "weight_factor": 1.6}
    url = f"{settings.ORS_URL}/v2/directions/driving-hgv/geojson"
    headers = {"Authorization": settings.ORS_API_KEY, "User-Agent": settings.HTTP_USER_AGENT}
    try:
        resp = requests.post(url, json=body, headers=headers, timeout=60)
        if resp.status_code == 400 and alternatives:
            # ORS limits alternative routes to shorter trips; retry for a single route.
            body.pop("alternative_routes")
            resp = requests.post(url, json=body, headers=headers, timeout=60)
    except requests.RequestException as exc:
        raise RoutingError(f"Routing service unreachable: {exc}") from exc
    data = resp.json() if resp.content else {}
    if resp.status_code in (401, 403):
        raise RoutingError("OpenRouteService rejected the API key. Check ORS_API_KEY in your .env file.")
    if resp.status_code != 200:
        err = data.get("error")
        raise RoutingError((err.get("message") if isinstance(err, dict) else err) or f"Routing failed ({resp.status_code})")

    routes = []
    for feat in data.get("features", []):
        props = feat["properties"]
        coords = [(c[1], c[0]) for c in feat["geometry"]["coordinates"]]
        route = RawRoute(
            coords=coords,
            distance_m=props["summary"]["distance"],
            duration_s=props["summary"]["duration"],  # truck profile: no scaling needed
            summary=_ors_summary(props.get("segments", [])),
        )
        route.cells = _cells(coords)
        routes.append(route)
    if not routes:
        raise RoutingError("No drivable route found.")
    return routes


def _request(points: list[tuple[float, float]], alternatives: bool) -> list[RawRoute]:
    if settings.ORS_API_KEY:
        return _request_ors(points, alternatives)
    path = ";".join(f"{lon:.6f},{lat:.6f}" for lat, lon in points)
    try:
        resp = requests.get(
            f"{settings.OSRM_URL}/route/v1/driving/{path}",
            params={
                "alternatives": "3" if alternatives else "false",
                "overview": "full",
                "geometries": "geojson",
                "steps": "true",
            },
            headers={"User-Agent": settings.HTTP_USER_AGENT},
            timeout=40,
        )
    except requests.RequestException as exc:
        raise RoutingError(f"Routing service unreachable: {exc}") from exc
    data = resp.json() if resp.content else {}
    if resp.status_code != 200 or data.get("code") != "Ok":
        raise RoutingError(data.get("message") or data.get("code") or f"Routing failed ({resp.status_code})")

    routes = []
    for item in data["routes"]:
        coords = [(lat, lon) for lon, lat in item["geometry"]["coordinates"]]
        route = RawRoute(
            coords=coords,
            distance_m=item["distance"],
            duration_s=item["duration"] * settings.TRUCK_TIME_FACTOR,
            summary=_summary_from_steps(item.get("legs", [])),
        )
        route.cells = _cells(coords)
        routes.append(route)
    return routes


def _is_duplicate(candidate: RawRoute, existing: list[RawRoute]) -> bool:
    for other in existing:
        overlap = len(candidate.cells & other.cells) / max(1, min(len(candidate.cells), len(other.cells)))
        if overlap > 0.92:
            return True
    return False


def get_routes(origin: tuple[float, float], dest: tuple[float, float], want: int = 3) -> list[RawRoute]:
    routes = _request([origin, dest], alternatives=True)
    unique: list[RawRoute] = []
    for r in routes:
        if not _is_duplicate(r, unique):
            unique.append(r)

    if len(unique) < want:
        base = unique[0]
        cum = cumulative_m(base.coords)
        heading = bearing_deg(origin, dest)
        offset = min(max(base.distance_m * 0.14, 12_000), 90_000)
        attempts = 0
        for frac in (0.5, 0.35, 0.65):
            mid = point_at(base.coords, cum, cum[-1] * frac)[:2]
            for scale in (1.0, 1.8):
                for side in (90, -90):
                    if len(unique) >= want or attempts >= 8:
                        break
                    attempts += 1
                    via = destination_point(mid, (heading + side) % 360, offset * scale)
                    try:
                        found = _request([origin, via, dest], alternatives=False)
                    except RoutingError:
                        continue
                    cand = found[0]
                    if cand.distance_m > base.distance_m * 1.8:
                        continue
                    if not _is_duplicate(cand, unique):
                        unique.append(cand)
    unique.sort(key=lambda r: r.duration_s)
    return unique[:want]
