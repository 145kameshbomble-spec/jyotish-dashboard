"""A KP chart: Placidus cusps under the KP (Krishnamurti) ayanamsa, star/sub/sub-sub
lords for every cusp and planet, the four-level significators, and ruling planets.

Parashari stays the app's default; this is a separate view, as KP is a separate system
with its own house division and its own reading conventions.
"""
from __future__ import annotations

from datetime import datetime

import swisseph as swe

from backend.engine.core import (
    SIGN_LORDS, SIGNS, ayanamsa_id, julian_day_utc, norm360, sidereal_longitudes, sign_index,
)

from .lords import lords_for

KP_AYANAMSA = "kp"
GRAHAS = ("Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu")

SOURCE = {"text": "Krishnamurti Paddhati (KP) - standard method", "chapter": None, "verse": None}


def placidus_cusps(jd_ut: float, latitude: float, longitude: float) -> list[float]:
    """Twelve Placidus cusps as sidereal longitudes under the KP ayanamsa."""
    swe.set_sid_mode(ayanamsa_id(KP_AYANAMSA), 0, 0)
    ayanamsa_value = swe.get_ayanamsa_ut(jd_ut)
    cusps, _ascmc = swe.houses(jd_ut, latitude, longitude, b"P")
    return [norm360(cusp - ayanamsa_value) for cusp in cusps[:12]]


def _house_of(longitude: float, cusps: list[float]) -> int:
    """Which Placidus house a longitude falls in. Houses are unequal under Placidus, so
    this walks the cusps rather than dividing by sign."""
    position = norm360(longitude)
    for index in range(12):
        start = cusps[index]
        end = cusps[(index + 1) % 12]
        span = norm360(end - start)
        if norm360(position - start) < span:
            return index + 1
    return 12


def _significators(planet_houses: dict[str, int], cusp_house_lords: dict[int, str],
                   planet_star_lords: dict[str, str]) -> dict[int, dict]:
    """The standard KP four levels for each house:

    A - planets sitting in the star of a planet that occupies the house
    B - planets occupying the house
    C - planets sitting in the star of the house's (sign) lord
    D - the house's (sign) lord
    """
    significators: dict[int, dict] = {}
    for house in range(1, 13):
        occupants = sorted(p for p, h in planet_houses.items() if h == house)
        house_lord = cusp_house_lords[house]
        level_a = sorted(p for p, star in planet_star_lords.items() if star in occupants)
        level_c = sorted(p for p, star in planet_star_lords.items() if star == house_lord)
        significators[house] = {
            "level_a_in_star_of_occupants": level_a,
            "level_b_occupants": occupants,
            "level_c_in_star_of_house_lord": level_c,
            "level_d_house_lord": house_lord,
            "all": sorted(set(level_a) | set(occupants) | set(level_c) | {house_lord}),
        }
    return significators


def ruling_planets(jd_ut: float, latitude: float, longitude: float, weekday_lord: str) -> dict:
    """The KP ruling planets for a moment: the day lord plus the sign, star and sub
    lords of the Moon and of the ascendant."""
    positions = sidereal_longitudes(jd_ut, KP_AYANAMSA)
    cusps = placidus_cusps(jd_ut, latitude, longitude)

    moon = lords_for(positions["Moon"]["longitude"])
    ascendant = lords_for(cusps[0])

    planets = {
        "day_lord": weekday_lord,
        "moon_sign_lord": moon["sign_lord"],
        "moon_star_lord": moon["star_lord"],
        "moon_sub_lord": moon["sub_lord"],
        "ascendant_sign_lord": ascendant["sign_lord"],
        "ascendant_star_lord": ascendant["star_lord"],
        "ascendant_sub_lord": ascendant["sub_lord"],
    }
    return {"planets": planets, "unique": sorted(set(planets.values()))}


WEEKDAY_LORDS = {0: "Moon", 1: "Mars", 2: "Mercury", 3: "Jupiter", 4: "Venus", 5: "Saturn", 6: "Sun"}


def build_kp_chart(birth_utc: datetime, latitude: float, longitude: float, node_type: str = "mean") -> dict:
    jd_ut = julian_day_utc(birth_utc)
    positions = sidereal_longitudes(jd_ut, KP_AYANAMSA, node_type)
    cusps = placidus_cusps(jd_ut, latitude, longitude)

    cusp_rows = []
    cusp_house_lords: dict[int, str] = {}
    for index, cusp in enumerate(cusps, start=1):
        row = lords_for(cusp)
        row["house"] = index
        cusp_rows.append(row)
        cusp_house_lords[index] = SIGN_LORDS[sign_index(cusp)]

    planet_rows = []
    planet_houses: dict[str, int] = {}
    planet_star_lords: dict[str, str] = {}
    for planet in GRAHAS:
        row = lords_for(positions[planet]["longitude"])
        row["planet"] = planet
        row["house"] = _house_of(positions[planet]["longitude"], cusps)
        row["retrograde"] = positions[planet]["retrograde"]
        planet_rows.append(row)
        planet_houses[planet] = row["house"]
        planet_star_lords[planet] = row["star_lord"]

    return {
        "system": "kp",
        "ayanamsa": KP_AYANAMSA,
        "house_system": "placidus",
        "cusps": cusp_rows,
        "planets": planet_rows,
        "significators": _significators(planet_houses, cusp_house_lords, planet_star_lords),
        "ruling_planets": ruling_planets(jd_ut, latitude, longitude, WEEKDAY_LORDS[birth_utc.weekday()]),
        "source": SOURCE,
        "source_status": "needs_review",
        "note_en": "KP is a separate system from the Parashari readings elsewhere in this app: different ayanamsa, Placidus houses, and its own significator logic. The two are not meant to be merged.",
        "note_hi": "केपी इस ऐप के अन्य पराशरी फलादेश से एक अलग पद्धति है: भिन्न अयनांश, प्लेसिडस भाव, और अपना स्वतंत्र कारक-तंत्र। दोनों को मिलाना अभीष्ट नहीं है।",
    }
