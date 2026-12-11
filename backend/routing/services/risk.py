"""Weather risk classification.

Thresholds come straight from the assignment's risk table. Where the table has
shared boundaries (e.g. rain 0.25 appears in both Moderate and High) the lower
band owns the boundary value for rain/snow ("0.10-0.25" -> Moderate includes
0.25), and the higher band owns it for wind ("35-44" -> High starts at 35).
"""
from __future__ import annotations

LOW, MODERATE, HIGH, SEVERE, NO_TRAVEL = range(5)
LEVEL_KEYS = ["low", "moderate", "high", "severe", "no_travel"]
LEVEL_LABELS = ["Low", "Moderate", "High", "Severe", "No Travel"]

HEAVY_LOAD_NO_TRAVEL_LBS = 30_000  # with 45-54 mph wind -> No Travel
HEAVY_LOAD_SEVERE_LBS = 40_000  # with 35-44 mph wind -> Severe


def wind_level(mph: float) -> int:
    if mph >= 55:
        return NO_TRAVEL
    if mph >= 45:
        return SEVERE
    if mph >= 35:
        return HIGH
    if mph >= 25:
        return MODERATE
    return LOW


def rain_level(in_per_hr: float) -> int:
    if in_per_hr > 1.00:
        return NO_TRAVEL
    if in_per_hr > 0.50:
        return SEVERE
    if in_per_hr > 0.25:
        return HIGH
    if in_per_hr >= 0.10:
        return MODERATE
    return LOW


def snow_level(in_per_hr: float) -> int:
    if in_per_hr > 3.0:
        return NO_TRAVEL
    if in_per_hr > 2.0:
        return SEVERE
    if in_per_hr > 1.0:
        return HIGH
    if in_per_hr >= 0.5:
        return MODERATE
    return LOW


def load_adjusted_wind_level(mph: float, load_lbs: float) -> tuple[int, str | None]:
    """Apply the load rules on top of the wind level.

    Returns (level, explanation-or-None). The explanation is only set when the
    load rule is what raised the level.
    """
    base = wind_level(mph)
    if mph >= 45 and load_lbs > HEAVY_LOAD_NO_TRAVEL_LBS and base < NO_TRAVEL:
        return NO_TRAVEL, (
            f"{load_lbs:,.0f} lb load with {mph:.0f} mph wind (45-54 mph and over 30,000 lb) is No Travel"
        )
    if 35 <= mph < 45 and load_lbs > HEAVY_LOAD_SEVERE_LBS and base < SEVERE:
        return SEVERE, (
            f"{load_lbs:,.0f} lb load with {mph:.0f} mph wind (35-44 mph and over 40,000 lb) is Severe"
        )
    return base, None


def assess(wind_mph: float, rain_in_hr: float, snow_in_hr: float, load_lbs: float) -> dict:
    """Overall risk at one checkpoint = worst of wind (load adjusted), rain, snow."""
    w, load_note = load_adjusted_wind_level(wind_mph, load_lbs)
    r = rain_level(rain_in_hr)
    s = snow_level(snow_in_hr)
    level = max(w, r, s)

    drivers = []
    if w >= MODERATE:
        drivers.append(f"Wind {wind_mph:.0f} mph: {LEVEL_LABELS[wind_level(wind_mph)]}")
    if r >= MODERATE:
        drivers.append(f"Rain {rain_in_hr:.2f} in/hr: {LEVEL_LABELS[r]}")
    if s >= MODERATE:
        drivers.append(f"Snow {snow_in_hr:.2f} in/hr: {LEVEL_LABELS[s]}")
    if load_note:
        drivers.append(load_note)

    return {
        "level": level,
        "key": LEVEL_KEYS[level],
        "label": LEVEL_LABELS[level],
        "score": level,  # 0-4 numeric score used for "average risk"
        "components": {"wind": w, "rain": r, "snow": s},
        "drivers": drivers,
    }
