# Weather-Aware Truck Routing

React + Django app that helps a truck driver pick the safest of three routes using the forecast
weather at the time the truck will actually reach each point, adjusted for load weight.

API keys are optional: routing is **OSRM**, forecasts are **Open-Meteo**, geocoding is **Nominatim (OpenStreetMap)**.

## Using OpenRouteService (truck routing, recommended)

1. Sign up free at https://openrouteservice.org/dev/#/signup and create a token.
2. Copy `.env.example` to `.env` (project root or `backend/`) and set `ORS_API_KEY=your_token`.
3. Restart the backend. Routes now use the `driving-hgv` truck profile with real truck drive times
   (ORS only offers built-in alternatives on short trips; longer trips get extra options via side waypoints).

Without a key the app uses OSRM (car profile, time x1.15).

## Run locally

```bash
# 1. backend (http://127.0.0.1:8000)
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python manage.py runserver

# 2. frontend (http://localhost:5173, proxies /api to Django)
cd frontend
npm install
npm run dev
```

Tests: `cd backend && python manage.py test`

## Deploy (one container)

`Dockerfile` builds the React app and serves it plus the API from Django (WhiteNoise).
On Render / Railway / Fly: create a Web Service from this repo (Docker), set `DJANGO_SECRET_KEY`,
`DJANGO_ALLOWED_HOSTS=<your-host>`. Health check path: `/api/health/`.

## How it works

`POST /api/plan/` `{origin, destination, departure, load_lbs, interval_miles}`

1. **Routes** (`services/osrm.py`): OSRM alternatives (up to 3). If fewer come back, extra options are
   made by routing via a point pushed sideways from the route midpoint; near-duplicates are dropped.
   Route summaries ("via I 80 / I 76") come from the roads carrying the most distance.
2. **Checkpoints** (`planner.sample_checkpoints`): every 10 / 25 / 50 miles plus origin and destination.
   Each checkpoint owns half the gap either side of it, so "miles at each risk level" sums to the route length.
3. **ETA**: `departure + route duration * (checkpoint mile / route miles)`. OSRM has only a car profile,
   so durations are multiplied by `TRUCK_TIME_FACTOR` (default 1.15).
4. **Weather** (`services/weather.py`): one batched Open-Meteo call (up to 50 points) for hourly wind (mph),
   rain + showers (in/hr) and snowfall (in/hr). Each checkpoint reads the hour nearest its ETA. Results are cached 30 min.
5. **Risk** (`services/risk.py`): level = worst of wind, rain, snow, then load rules applied:
   - wind >= 55 mph: No Travel for any load
   - 45-54 mph and load > 30,000 lb: No Travel
   - 35-44 mph and load > 40,000 lb: Severe

   Boundary handling: wind bands start at their lower number (35 is High). Rain/snow bands include their
   upper number (0.25 in/hr is Moderate; above it is High).
6. **Recommendation** (`planner.recommend`): routes with any No Travel checkpoint are excluded unless all have one.
   Remaining routes are compared by (1) fewest Severe miles, (2) fewest High miles, (3) lowest mile-weighted average risk
   (Low=0 ... No Travel=4), (4) shortest time. Miles are bucketed to 2 mi and average risk to 0.05 so negligible
   differences do not beat a much faster route. The response includes a plain-language reason.
7. **Heatmap**: for every checkpoint location the backend returns the risk level for each of the next 48 hours after
   departure. The slider (0-48 h) only swaps the intensity values on a set of blurred risk-colored circles, so scrubbing is instant.

## Frontend

- Place search with autocomplete, departure picker, load presets, 10/25/50 mile spacing.
- Route cards with ETA, drive time, miles by risk level, severe/high miles, recommended badge.
- Map: all routes, selected route colored segment by segment by risk, checkpoint markers with popups
  (ETA, wind, rain, snow, why it is risky), heatmap with play/pause forecast slider.
- Checkpoint table; click a row to fly to it on the map.

## Assumptions and limits

- Open-Meteo forecast horizon is 16 days; departures must be within the next 13 days.
- Wind uses 10 m sustained speed (gusts are not used). Snowfall is Open-Meteo's snow depth, not liquid equivalent.
- OSRM's public demo server and Nominatim are for light use. For production, self-host OSRM or swap
  `services/osrm.py` for OpenRouteService/Mapbox (truck profile) without touching the rest.
- No road-specific truck restrictions (height, weight limits) are modeled.

## Loom walkthrough outline (5-10 min)

1. Demo: Denver to Salt Lake City, heavy load, departing soon. Show three routes and the recommendation reason.
2. Change load from 25k to 45k lb and re-run: show how the load rules change levels.
3. Click a checkpoint: ETA and weather at that time. Show the table.
4. Heatmap slider: scrub 0-48 h, press play.
5. Code tour: `risk.py` (rules + tests), `planner.py` (sampling, recommendation), `weather.py` (batching/cache), `MapView.jsx`.
