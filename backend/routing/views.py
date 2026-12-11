import json
from datetime import datetime, timezone

import requests
from django.http import JsonResponse
from django.views.decorators.http import require_GET, require_POST

from .services import geocode
from .services.planner import PlanError, plan

ALLOWED_INTERVALS = (10, 25, 50)


def _error(message: str, status: int = 400) -> JsonResponse:
    return JsonResponse({"error": message}, status=status)


@require_GET
def health(request):
    return JsonResponse({"status": "ok"})


@require_GET
def geocode_view(request):
    try:
        results = geocode.search_places(request.GET.get("q", ""))
    except requests.RequestException:
        return _error("Place search is unavailable right now. Try again in a moment.", 502)
    return JsonResponse({"results": results})


def _place(value, name: str) -> dict:
    try:
        lat, lon = float(value["lat"]), float(value["lon"])
    except (TypeError, KeyError, ValueError):
        raise PlanError(f"Choose a {name} from the suggestions.")
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        raise PlanError(f"The {name} coordinates are out of range.")
    return {"lat": lat, "lon": lon, "label": str(value.get("label", ""))}


def parse_request(body: dict) -> dict:
    origin = _place(body.get("origin"), "origin")
    destination = _place(body.get("destination"), "destination")

    try:
        departure = datetime.fromisoformat(str(body.get("departure")).replace("Z", "+00:00"))
    except ValueError:
        raise PlanError("Departure date/time is not valid.")
    if departure.tzinfo is None:
        departure = departure.replace(tzinfo=timezone.utc)

    try:
        load_lbs = float(body.get("load_lbs"))
    except (TypeError, ValueError):
        raise PlanError("Load weight must be a number in pounds.")
    if not 0 <= load_lbs <= 140_000:
        raise PlanError("Load weight must be between 0 and 140,000 lb.")

    try:
        interval = int(body.get("interval_miles", 25))
    except (TypeError, ValueError):
        interval = 0
    if interval not in ALLOWED_INTERVALS:
        raise PlanError("Checkpoint spacing must be 10, 25 or 50 miles.")

    return {
        "origin": origin,
        "destination": destination,
        "departure": departure.astimezone(timezone.utc),
        "load_lbs": load_lbs,
        "interval_miles": interval,
    }


@require_POST
def plan_view(request):
    try:
        body = json.loads(request.body or b"{}")
    except json.JSONDecodeError:
        return _error("Request body must be JSON.")
    try:
        params = parse_request(body)
        result = plan(**params)
    except PlanError as exc:
        return _error(str(exc), exc.status)
    result["origin"], result["destination"] = params["origin"], params["destination"]
    return JsonResponse(result)
