"""Ashtakavarga transit strength: the natal Bhinnashtakavarga/Sarvashtakavarga grids
are fixed at birth (see backend/engine/strength.py); classical transit practice looks
up the bindu count for whichever sign a graha is CURRENTLY transiting, not a new
computation. This module just does that lookup for a set of transiting positions.
"""
from __future__ import annotations

from backend.engine.core import SIGNS, sign_index

TRANSIT_GRAHAS = ("Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn")


def transit_strength(natal_ashtakavarga: dict, transiting_positions: dict) -> dict:
    bav = natal_ashtakavarga["bav"]
    sav = natal_ashtakavarga["sav"]
    report = {}
    for planet in TRANSIT_GRAHAS:
        if planet not in transiting_positions:
            continue
        sign = sign_index(transiting_positions[planet]["longitude"])
        report[planet] = {
            "transiting_sign": SIGNS[sign],
            "bav_bindus": bav[planet][sign] if planet in bav else None,
            "sav_bindus": sav[sign],
        }
    return report
