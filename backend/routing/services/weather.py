"""Hourly forecast lookup via Open-Meteo (free, no API key)."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

import requests
from django.conf import settings
from django.core.cache import cache

BATCH = 50
CACHE_SECONDS = 30 * 60
HOURLY_VARS = "wind_speed_10m,rain,showers,snowfall"


class WeatherError(Exception):
    pass


def grid_key(lat: float, lon: float) -> tuple[float, float]:
    """Open-Meteo's grid is ~0.1 degrees, so 2-decimal rounding loses nothing and dedupes requests."""
    return round(lat, 2), round(lon, 2)


def _num(value) -> float:
    return float(value) if value is not None else 0.0


def _fetch_batch(keys: list[tuple[float, float]], first_day: str, last_day: str) -> list[dict]:
    try:
        resp = requests.get(
            settings.OPEN_METEO_URL,
            params={
                "latitude": ",".join(str(k[0]) for k in keys),
                "longitude": ",".join(str(k[1]) for k in keys),
                "hourly": HOURLY_VARS,
                "wind_speed_unit": "mph",
                "precipitation_unit": "inch",
                "timezone": "UTC",
                "start_date": first_day,
                "end_date": last_day,
            },
            headers={"User-Agent": settings.HTTP_USER_AGENT},
            timeout=40,
        )
    except requests.RequestException as exc:
        raise WeatherError(f"Weather service unreachable: {exc}") from exc
    if resp.status_code != 200:
        reason = resp.json().get("reason") if resp.content else resp.status_code
        raise WeatherError(f"Weather service error: {reason}")
    data = resp.json()
    return data if isinstance(data, list) else [data]


def fetch_hourly(keys: list[tuple[float, float]], start_hour: datetime, hours: int) -> dict:
    """Return {grid_key: {"wind": [...], "rain": [...], "snow": [...]}}.

    Every list has hours+1 entries and index 0 is `start_hour` (UTC, on the hour).
    Wind is mph; rain and snow are inches per hour.
    """
    start_hour = start_hour.astimezone(timezone.utc).replace(minute=0, second=0, microsecond=0)
    result: dict = {}
    missing: list[tuple[float, float]] = []
    for key in dict.fromkeys(keys):
        cached = cache.get(("wx", key, start_hour.isoformat(), hours))
        if cached:
            result[key] = cached
        else:
            missing.append(key)

    first_day = start_hour.date().isoformat()
    last_day = (start_hour + timedelta(hours=hours)).date().isoformat()
    day_start = datetime.combine(start_hour.date(), datetime.min.time(), tzinfo=timezone.utc)
    offset = int((start_hour - day_start).total_seconds() // 3600)

    for i in range(0, len(missing), BATCH):
        chunk = missing[i : i + BATCH]
        for key, payload in zip(chunk, _fetch_batch(chunk, first_day, last_day)):
            h = payload["hourly"]
            window = slice(offset, offset + hours + 1)
            series = {
                "wind": [_num(v) for v in h["wind_speed_10m"][window]],
                # Open-Meteo splits liquid precipitation into "rain" (frontal) and "showers" (convective).
                "rain": [_num(a) + _num(b) for a, b in zip(h["rain"][window], h["showers"][window])],
                "snow": [_num(v) for v in h["snowfall"][window]],
            }
            result[key] = series
            cache.set(("wx", key, start_hour.isoformat(), hours), series, CACHE_SECONDS)
    return result
