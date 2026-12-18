"""Builds a flat facts dict from a built chart, for the condition DSL to evaluate against."""
from __future__ import annotations

from backend.engine.core import SIGN_LORDS, SIGNS

GRAHAS = ("Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu")

# Full-aspect (graha drishti) houses counted from a planet's own house, beyond the
# 7th-house aspect every planet casts. Standard Parashari rule.
SPECIAL_ASPECTS = {"Mars": (4, 8), "Jupiter": (5, 9), "Saturn": (3, 10)}


def _house_from(ref_sign_index: int, target_sign_index: int) -> int:
    return (target_sign_index - ref_sign_index) % 12 + 1


def build_facts(chart: dict) -> dict:
    lagna_sign_index = SIGNS.index(chart["lagna"]["sign"])
    planet_sign_index = {p["name"]: SIGNS.index(p["sign"]) for p in chart["planets"]}
    combust_names = {item["planet"] for item in chart["combustion"]}
    war_names = {name for war in chart["planetary_war"] for name in war["planets"]}

    planets = {}
    for p in chart["planets"]:
        name = p["name"]
        planets[name] = {
            "house": p["house"],
            "sign": p["sign"],
            "sign_index": planet_sign_index[name],
            "dignity": p["dignity"],
            "retrograde": p["retrograde"],
            "combust": name in combust_names,
            "war": name in war_names,
            "nakshatra": p["nakshatra"],
            "longitude": p["longitude"],
        }

    house_sign = {h["house"]: h["sign"] for h in chart["houses"]["whole_sign"]}
    house_lord = {house: SIGN_LORDS[SIGNS.index(sign)] for house, sign in house_sign.items()}

    houses_of_planet = {}
    for house, lord in house_lord.items():
        houses_of_planet.setdefault(lord, []).append(house)

    aspects_on_house = {h: set() for h in range(1, 13)}
    for name, data in planets.items():
        houses_cast = {((data["house"] - 1 + 6) % 12) + 1}
        for offset in SPECIAL_ASPECTS.get(name, ()):
            houses_cast.add(((data["house"] - 1 + offset - 1) % 12) + 1)
        for house in houses_cast:
            aspects_on_house[house].add(name)

    return {
        "lagna_sign": chart["lagna"]["sign"],
        "lagna_sign_index": lagna_sign_index,
        "moon_nakshatra": chart["panchang"]["nakshatra"],
        "planets": planets,
        "house_sign": house_sign,
        "house_lord": house_lord,
        "houses_of_planet": houses_of_planet,
        "aspects_on_house": aspects_on_house,
        "shadbala": chart["shadbala"],
        "functional_nature": chart["functional_nature"],
    }


def house_from_reference(facts: dict, planet: str, reference: str) -> int:
    """House of `planet` counted from `reference` ("lagna", "Moon", or any graha name)."""
    if reference.lower() == "lagna":
        ref_index = facts["lagna_sign_index"]
    else:
        ref_index = facts["planets"][reference]["sign_index"]
    return _house_from(ref_index, facts["planets"][planet]["sign_index"])


def planets_in_house(facts: dict, house: int, exclude: tuple[str, ...] = ()) -> list[str]:
    return [name for name, data in facts["planets"].items() if data["house"] == house and name not in exclude]


def relative_shadbala_rank(chart: dict, planet: str) -> str:
    """"weak" / "average" / "strong", ranked against the other six classical grahas in
    THIS chart, rather than against the fixed `required_minimum` rupas. The Shadbala
    formula in backend/engine/strength.py is an explicitly provisional placeholder
    (see docs/METHODS.md) whose absolute scale does not yet line up with those
    classical minimums, so an absolute "meets_minimum" check would mark every planet
    weak (or, if rescaled, every planet strong) regardless of the chart. Relative
    ranking stays meaningful either way and should be replaced once Shadbala is
    validated against Jagannatha Hora.
    """
    shadbala = chart["shadbala"]
    if planet not in shadbala:
        return "average"
    ranked = sorted(shadbala, key=lambda name: shadbala[name]["rupas"])
    index = ranked.index(planet)
    total = len(ranked)
    if index < total // 3:
        return "weak"
    if index >= total - total // 3:
        return "strong"
    return "average"
