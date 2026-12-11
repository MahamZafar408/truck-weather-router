import requests
from django.conf import settings
from django.core.cache import cache


def search_places(query: str, limit: int = 5) -> list[dict]:
    query = query.strip()
    if len(query) < 3:
        return []
    cache_key = f"geocode:{query.lower()}"
    cached = cache.get(cache_key)
    if cached is not None:
        return cached

    resp = requests.get(
        settings.NOMINATIM_URL,
        params={
            "q": query,
            "format": "jsonv2",
            "limit": limit,
            "countrycodes": settings.GEOCODE_COUNTRIES,
            "addressdetails": 0,
        },
        headers={"User-Agent": settings.HTTP_USER_AGENT},
        timeout=10,
    )
    resp.raise_for_status()
    results = [
        {"label": item["display_name"], "lat": float(item["lat"]), "lon": float(item["lon"])}
        for item in resp.json()
    ]
    cache.set(cache_key, results, 60 * 60 * 24)
    return results
