"""Samples planetary positions once per day over a date range. Noon UTC is used as the
representative moment for each day (a common convention for daily ephemeris tables) -
this is day-level forecasting, not a birth-time-precision calculation, so sub-day
precision is not the goal; ingress/station/nakshatra-change dates found this way are
accurate to the day, which is what a monthly/yearly forecast needs.
"""
from __future__ import annotations

from datetime import date, datetime, timedelta, timezone

import swisseph as swe

from backend.engine.core import ayanamsa_id, julian_day_utc, norm360, sidereal_longitudes

GRAHAS = ("Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu")
SLOW_GRAHAS = ("Jupiter", "Saturn", "Rahu", "Ketu")

_SWE_IDS = {
    "Sun": swe.SUN, "Moon": swe.MOON, "Mars": swe.MARS, "Mercury": swe.MERCURY,
    "Jupiter": swe.JUPITER, "Venus": swe.VENUS, "Saturn": swe.SATURN,
}


def date_range(start: date, end: date):
    cursor = start
    while cursor <= end:
        yield cursor
        cursor += timedelta(days=1)


def positions_on(day: date, ayanamsa: str = "lahiri", node_type: str = "mean") -> dict:
    noon_utc = datetime(day.year, day.month, day.day, 12, 0, tzinfo=timezone.utc)
    jd_ut = julian_day_utc(noon_utc)
    return sidereal_longitudes(jd_ut, ayanamsa, node_type)


def positions_series(start: date, end: date, ayanamsa: str = "lahiri", node_type: str = "mean") -> list[tuple[date, dict]]:
    return [(day, positions_on(day, ayanamsa, node_type)) for day in date_range(start, end)]


def single_longitude_on(day: date, planet: str, ayanamsa: str = "lahiri") -> float:
    """Sidereal longitude of ONE graha. Scans that only track a slow planet (Sade Sati
    needs Saturn alone, over a century) would otherwise pay for all nine every day -
    and pyswisseph is roughly 10x slower on a worker thread, which is exactly where
    FastAPI runs sync endpoints, so the saved calls matter a lot in the API."""
    noon_utc = datetime(day.year, day.month, day.day, 12, 0, tzinfo=timezone.utc)
    jd_ut = julian_day_utc(noon_utc)
    swe.set_sid_mode(ayanamsa_id(ayanamsa), 0, 0)
    tropical = swe.calc_ut(jd_ut, _SWE_IDS[planet], swe.FLG_SWIEPH)[0][0]
    return norm360(tropical - swe.get_ayanamsa_ut(jd_ut))
