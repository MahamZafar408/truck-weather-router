import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

# Minimal .env loader (backend/.env or project-root .env) so no extra package is needed.
for _env in (BASE_DIR / ".env", BASE_DIR.parent / ".env"):
    if _env.exists():
        for _line in _env.read_text().splitlines():
            _line = _line.strip()
            if _line and not _line.startswith("#") and "=" in _line:
                _k, _v = _line.split("=", 1)
                os.environ.setdefault(_k.strip(), _v.strip().strip('"').strip("'"))

SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", "dev-only-insecure-key")
DEBUG = os.environ.get("DJANGO_DEBUG", "1") == "1"
ALLOWED_HOSTS = os.environ.get("DJANGO_ALLOWED_HOSTS", "*").split(",") + ["localhost", "127.0.0.1"]

INSTALLED_APPS = [
    "django.contrib.staticfiles",
    "corsheaders",
    "routing",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.middleware.common.CommonMiddleware",
]

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"

# No database is needed: the app is stateless and caches in memory.
DATABASES = {}
CACHES = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}}

# Map tile servers (OpenStreetMap) reject requests that carry no Referer, and Django's
# default policy ("same-origin") strips it for cross-origin requests such as tiles.
SECURE_REFERRER_POLICY = "strict-origin-when-cross-origin"

USE_TZ = True
TIME_ZONE = "UTC"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"

# In production the built React app is served by Django (via WhiteNoise).
_dist = Path(os.environ.get("FRONTEND_DIST", BASE_DIR.parent / "frontend" / "dist"))
if _dist.exists():
    WHITENOISE_ROOT = _dist
    WHITENOISE_INDEX_FILE = True

CORS_ALLOW_ALL_ORIGINS = os.environ.get("CORS_ALLOW_ALL", "1") == "1"

# --- App configuration (all overridable via env vars) -----------------------
OSRM_URL = os.environ.get("OSRM_URL", "https://router.project-osrm.org")
OPEN_METEO_URL = os.environ.get("OPEN_METEO_URL", "https://api.open-meteo.com/v1/forecast")
NOMINATIM_URL = os.environ.get("NOMINATIM_URL", "https://nominatim.openstreetmap.org/search")
GEOCODE_COUNTRIES = os.environ.get("GEOCODE_COUNTRIES", "us,ca")
# OSRM only has a car profile; trucks are slower, so durations are scaled.
TRUCK_TIME_FACTOR = float(os.environ.get("TRUCK_TIME_FACTOR", "1.15"))
HTTP_USER_AGENT = os.environ.get("HTTP_USER_AGENT", "weather-aware-truck-router/1.0 (demo)")

# Optional: set ORS_API_KEY (free at openrouteservice.org) to use real truck routing.
# Without it the app falls back to OSRM, which needs no key.
ORS_API_KEY = os.environ.get("ORS_API_KEY", "")
ORS_URL = os.environ.get("ORS_URL", "https://api.heigit.org/openrouteservice")