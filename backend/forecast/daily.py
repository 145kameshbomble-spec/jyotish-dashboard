"""Daily panchang extras for a given date and location: Rahu Kaal, Yamaganda, Gulika
Kaal (the day from sunrise to sunset split into 8 equal parts, with a fixed weekday ->
part mapping), Abhijit Muhurta (the 8th of 15 equal muhurtas spanning sunrise-sunset),
and Tara Bala / Chandra Bala for a given natal Moon position.

The weekday -> segment tables below are the commonly published ones used by most
panchang calculators; source_status is needs_review, as always, per the product
principle of never inventing a specific citation.
"""
from __future__ import annotations

from datetime import date, datetime, timezone
from zoneinfo import ZoneInfo

from backend.engine.core import julian_day_utc, nakshatra_for, sign_index
from backend.engine.panchang import panchang, sunrise_sunset_for_local_date
from backend.engine.places import timezone_for

from .daily_positions import positions_on

# Weekday index: Monday=0 ... Sunday=6 (Python's date.weekday() convention).
# Segment index: 1-8, counting from sunrise.
RAHU_KAAL_SEGMENT = {0: 2, 1: 7, 2: 5, 3: 6, 4: 4, 5: 3, 6: 8}
YAMAGANDA_SEGMENT = {0: 4, 1: 3, 2: 2, 3: 1, 4: 7, 5: 6, 6: 5}
GULIKA_SEGMENT = {0: 6, 1: 5, 2: 4, 3: 3, 4: 2, 5: 1, 6: 7}

TARA_NAMES = ("Janma", "Sampat", "Vipat", "Kshema", "Pratyak", "Sadhaka", "Vadha", "Mitra", "Parama Mitra")
TARA_QUALITY = {
    "Janma": "caution", "Sampat": "good", "Vipat": "avoid", "Kshema": "good",
    "Pratyak": "avoid", "Sadhaka": "good", "Vadha": "avoid", "Mitra": "good", "Parama Mitra": "good",
}
CHANDRA_BALA_GOOD_HOUSES = (1, 3, 6, 7, 10, 11)


def _sun_times(target_date: date, latitude: float, longitude: float) -> tuple[datetime, datetime]:
    zone = ZoneInfo(timezone_for(latitude, longitude))
    return sunrise_sunset_for_local_date(target_date, zone, latitude, longitude)


def _segment(sunrise: datetime, sunset: datetime, index_1_based: int, total: int = 8) -> dict:
    day_length = sunset - sunrise
    part = day_length / total
    seg_start = sunrise + part * (index_1_based - 1)
    seg_end = seg_start + part
    return {"start_utc": seg_start.isoformat(), "end_utc": seg_end.isoformat()}


def day_quality_periods(target_date: date, latitude: float, longitude: float) -> dict:
    sunrise, sunset = _sun_times(target_date, latitude, longitude)
    weekday = target_date.weekday()

    muhurta = (sunset - sunrise) / 15
    midpoint = sunrise + (sunset - sunrise) / 2
    abhijit_start = midpoint - muhurta / 2
    abhijit_end = midpoint + muhurta / 2

    return {
        "sunrise_utc": sunrise.isoformat(), "sunset_utc": sunset.isoformat(),
        "rahu_kaal": _segment(sunrise, sunset, RAHU_KAAL_SEGMENT[weekday]),
        "yamaganda": _segment(sunrise, sunset, YAMAGANDA_SEGMENT[weekday]),
        "gulika_kaal": _segment(sunrise, sunset, GULIKA_SEGMENT[weekday]),
        "abhijit_muhurta": {"start_utc": abhijit_start.isoformat(), "end_utc": abhijit_end.isoformat()},
    }


def tara_bala(natal_moon_longitude: float, transit_moon_longitude: float) -> dict:
    natal_nak = nakshatra_for(natal_moon_longitude)["index"]
    transit_nak = nakshatra_for(transit_moon_longitude)["index"]
    count = ((transit_nak - natal_nak) % 27) + 1
    tara_index = (count - 1) % 9
    name = TARA_NAMES[tara_index]
    return {"count_from_natal_nakshatra": count, "tara": name, "quality": TARA_QUALITY[name]}


def chandra_bala(natal_moon_longitude: float, transit_moon_longitude: float) -> dict:
    house = (sign_index(transit_moon_longitude) - sign_index(natal_moon_longitude)) % 12 + 1
    return {"house_from_natal_moon": house, "quality": "good" if house in CHANDRA_BALA_GOOD_HOUSES else "caution"}


def daily_report(target_date: date, latitude: float, longitude: float, natal_moon_longitude: float,
                  ayanamsa: str = "lahiri", node_type: str = "mean") -> dict:
    timezone_name = timezone_for(latitude, longitude)
    zone = ZoneInfo(timezone_name)
    positions = positions_on(target_date, ayanamsa, node_type)
    noon = datetime(target_date.year, target_date.month, target_date.day, 12, 0, tzinfo=timezone.utc)
    jd_ut = julian_day_utc(noon)

    todays_panchang = panchang(jd_ut, latitude, longitude, noon, zone)
    quality_periods = day_quality_periods(target_date, latitude, longitude)

    return {
        "date": target_date.isoformat(), "timezone": timezone_name,
        "panchang": todays_panchang,
        "day_quality_periods": quality_periods,
        "tara_bala": tara_bala(natal_moon_longitude, positions["Moon"]["longitude"]),
        "chandra_bala": chandra_bala(natal_moon_longitude, positions["Moon"]["longitude"]),
    }
