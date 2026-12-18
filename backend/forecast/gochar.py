"""Gochar (transit) phalam from the natal Moon and from the natal lagna: for each
graha, a classically-cited set of houses (counted from the reference point) is read as
favourable, with Vedha (obstruction) rules that can cancel the result when a specific
other graha occupies a specific house at the same time.

These house-lists and Vedha pairs are the commonly published ones (found in most
Jyotish textbooks and panchang software), not independently re-derived from a specific
verse here - source_status is "needs_review" throughout, per the product principle of
never inventing a chapter/verse citation.
"""
from __future__ import annotations

from backend.engine.core import SIGNS, sign_index

# Classically favourable houses counted from the reference point (Moon or lagna).
FAVOURABLE_HOUSES = {
    "Sun": [3, 6, 10, 11],
    "Moon": [1, 3, 6, 7, 10, 11],
    "Mars": [3, 6, 11],
    "Mercury": [2, 4, 6, 8, 10, 11],
    "Jupiter": [2, 5, 7, 9, 11],
    "Venus": [1, 2, 3, 4, 5, 8, 9, 11, 12],
    "Saturn": [3, 6, 11],
    "Rahu": [3, 6, 11],
    "Ketu": [3, 6, 11],
}

# Vedha (obstruction): when `planet` transits one of its favourable houses listed as a
# key here, the result is cancelled if `vedha_planet` simultaneously occupies the
# paired house. This is a commonly cited but not exhaustively standardised table - only
# the most frequently published pairs are included here (needs_review, as always).
VEDHA_PAIRS = {
    "Sun": {3: ("Saturn", 12), 6: ("Moon", 9), 10: ("Venus", 4), 11: ("Mars", 5)},
    "Moon": {1: ("Sun", 7), 3: ("Mars", 9), 6: ("Mercury", 12), 7: ("Rahu", 1), 10: ("Jupiter", 4), 11: ("Saturn", 5)},
    "Mars": {3: ("Venus", 12), 6: ("Mercury", 9), 11: ("Jupiter", 5)},
    "Mercury": {2: ("Venus", 12), 4: ("Saturn", 10), 6: ("Mars", 9), 8: ("Jupiter", 2), 10: ("Sun", 4), 11: ("Moon", 5)},
    "Jupiter": {2: ("Mars", 12), 5: ("Sun", 11), 7: ("Rahu", 1), 9: ("Mercury", 3), 11: ("Saturn", 5)},
    "Venus": {1: ("Saturn", 7), 2: ("Moon", 12), 3: ("Sun", 9), 4: ("Rahu", 10), 5: ("Mercury", 11), 8: ("Jupiter", 2), 9: ("Mars", 3), 11: ("Venus", 5), 12: ("Saturn", 6)},
    "Saturn": {3: ("Mercury", 12), 6: ("Venus", 9), 11: ("Jupiter", 5)},
    "Rahu": {3: ("Mercury", 12), 6: ("Venus", 9), 11: ("Jupiter", 5)},
    "Ketu": {3: ("Mercury", 12), 6: ("Venus", 9), 11: ("Jupiter", 5)},
}


def _house_from(reference_sign_index: int, transit_sign_index: int) -> int:
    return (transit_sign_index - reference_sign_index) % 12 + 1


def gochar_report(transiting_positions: dict, reference_sign_index: int) -> dict:
    """One entry per graha: house counted from the reference sign, whether that house
    is classically favourable, and whether Vedha cancels it (another graha's transiting
    sign happens to occupy the paired obstruction house)."""
    transit_house = {
        planet: _house_from(reference_sign_index, sign_index(data["longitude"]))
        for planet, data in transiting_positions.items()
    }
    report = {}
    for planet, house in transit_house.items():
        favourable = house in FAVOURABLE_HOUSES.get(planet, [])
        vedha_active = False
        vedha_detail = None
        if favourable:
            pair = VEDHA_PAIRS.get(planet, {}).get(house)
            if pair:
                vedha_planet, vedha_house = pair
                if transit_house.get(vedha_planet) == vedha_house:
                    vedha_active = True
                    vedha_detail = {"planet": vedha_planet, "house": vedha_house}
        report[planet] = {
            "house": house, "favourable": favourable,
            "vedha_active": vedha_active, "vedha_detail": vedha_detail,
            "net_favourable": favourable and not vedha_active,
        }
    return report


def gochar_from_moon(transiting_positions: dict, natal_moon_longitude: float) -> dict:
    return gochar_report(transiting_positions, sign_index(natal_moon_longitude))


def gochar_from_lagna(transiting_positions: dict, natal_lagna_longitude: float) -> dict:
    return gochar_report(transiting_positions, sign_index(natal_lagna_longitude))
