from __future__ import annotations

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from .core import (
    bhava_cusps, birth_sensitive, combustion_and_war, divisional_charts,
    historical_utc_offset, julian_day_utc, planet_details, sidereal_longitudes,
    get_lagna, sripati_cusps, vimshottari_dasha, norm360, sign_index,
)
from .panchang import panchang
from .strength import ashtakavarga, shadbala, functional_nature, planet_status

AYANAMSA_CHOICES = ("lahiri", "raman", "kp", "true_chitrapaksha")


def format_offset(offset: timedelta) -> str:
    total_seconds = int(offset.total_seconds())
    sign = "+" if total_seconds >= 0 else "-"
    total_seconds = abs(total_seconds)
    hours, remainder = divmod(total_seconds, 3600)
    minutes, seconds = divmod(remainder, 60)
    return f"{sign}{hours:02d}:{minutes:02d}:{seconds:02d}"


def build_chart(
    name: str,
    birth_local: datetime,
    latitude: float,
    longitude: float,
    timezone_name: str,
    uncertainty_minutes: int = 0,
    ayanamsa: str = "lahiri",
    node_type: str = "mean",
    chart_style: str = "north",
    language: str = "en",
    year_days: float = 365.25,
) -> dict:
    if ayanamsa not in AYANAMSA_CHOICES:
        raise ValueError(f"Invalid ayanamsa: {ayanamsa}")
    if chart_style not in ("north", "south"):
        raise ValueError("chart_style must be north or south")

    zone = ZoneInfo(timezone_name)
    birth_utc, offset, resolved_zone = historical_utc_offset(birth_local, zone)
    jd_ut = julian_day_utc(birth_utc)

    longitudes = sidereal_longitudes(jd_ut, ayanamsa, node_type)
    lagna = get_lagna(jd_ut, latitude, longitude)
    planets = planet_details(longitudes, lagna["longitude"])
    divisional = divisional_charts(longitudes, lagna["longitude"])
    combust, wars = combustion_and_war(longitudes)

    birth_panchang = panchang(jd_ut, latitude, longitude, birth_utc, zone)
    dasha = vimshottari_dasha(longitudes["Moon"]["longitude"], birth_utc, year_days)
    shadbala_values = shadbala(longitudes, lagna["longitude"], jd_ut)
    vargas = ashtakavarga(longitudes, lagna["longitude"])

    active_maha = dasha["mahadashas"][0]["lord"]
    active_antar = dasha["mahadashas"][0]["antardashas"][0]["lord"]
    roles = functional_nature(sign_index(lagna["longitude"]))
    statuses = planet_status(planets, roles, combust, wars, active_maha, active_antar, shadbala_values)

    sensitivity = birth_sensitive(
        jd_ut,
        latitude,
        longitude,
        longitudes["Moon"]["longitude"],
        lagna["longitude"],
        sorted({-max(uncertainty_minutes, 1), max(uncertainty_minutes, 1), -5, 5, -30, 30}),
    )

    return {
        "schema_version": "1.0",
        "name": name,
        "birth": {
            "datetime_local": birth_local.isoformat(),
            "datetime_utc": birth_utc.isoformat(),
            "latitude": latitude,
            "longitude": longitude,
            "timezone": resolved_zone,
            "utc_offset": format_offset(offset),
            "uncertainty_minutes": uncertainty_minutes,
        },
        "settings": {
            "ayanamsa": ayanamsa,
            "node_type": node_type,
            "chart_style": chart_style,
            "language": language,
        },
        "lagna": lagna,
        "houses": {
            "whole_sign": bhava_cusps(lagna["longitude"]),
            "sripati_bhava_chalit": sripati_cusps(lagna["longitude"]),
        },
        "planets": planets,
        "divisional_charts": divisional,
        "panchang": birth_panchang,
        "dasha": dasha,
        "functional_nature": roles,
        "shadbala": shadbala_values,
        "ashtakavarga": vargas,
        "combustion": combust,
        "planetary_war": wars,
        "planet_status": statuses,
        "birth_time_sensitivity": sensitivity,
    }
