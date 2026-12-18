"""Jupiter-Saturn double transit: a classical event-timing technique that reads a
house as especially activated when both Jupiter and Saturn simultaneously influence it
(by occupation or their classical full aspects) from the natal lagna - rather than
either planet's transit alone.
"""
from __future__ import annotations

from datetime import date, timedelta

from backend.engine.core import sign_index

from .daily_positions import positions_series

_ONE_DAY = timedelta(days=1)

# Same full-aspect convention used in backend/rules/facts.py: every planet aspects its
# 7th house; Jupiter and Saturn each cast two further classical full aspects.
_JUPITER_ASPECTS = (5, 9)
_SATURN_ASPECTS = (3, 10)


def _houses_influenced(house: int, aspect_offsets: tuple[int, ...]) -> set[int]:
    influenced = {house, ((house - 1 + 6) % 12) + 1}
    for offset in aspect_offsets:
        influenced.add(((house - 1 + offset - 1) % 12) + 1)
    return influenced


def compute(natal_lagna_longitude: float, start: date, end: date, ayanamsa: str = "lahiri", node_type: str = "mean") -> list[dict]:
    lagna_sign_index = sign_index(natal_lagna_longitude)
    series = positions_series(start, end, ayanamsa, node_type)

    daily_overlap_house: list[tuple[date, int | None]] = []
    for day, positions in series:
        jupiter_house = (sign_index(positions["Jupiter"]["longitude"]) - lagna_sign_index) % 12 + 1
        saturn_house = (sign_index(positions["Saturn"]["longitude"]) - lagna_sign_index) % 12 + 1
        jupiter_reach = _houses_influenced(jupiter_house, _JUPITER_ASPECTS)
        saturn_reach = _houses_influenced(saturn_house, _SATURN_ASPECTS)
        overlap = jupiter_reach & saturn_reach
        # If more than one house is doubly influenced on a day, record all of them
        # (rare, but possible near a station); represented as one event per house.
        daily_overlap_house.append((day, sorted(overlap)))

    events: list[dict] = []
    open_houses: dict[int, date] = {}
    for day, houses in daily_overlap_house:
        houses_set = set(houses)
        for house in list(open_houses):
            if house not in houses_set:
                events.append({"house": house, "start": open_houses.pop(house).isoformat(), "end": (day - _ONE_DAY).isoformat()})
        for house in houses_set:
            if house not in open_houses:
                open_houses[house] = day
    for house, start_date in open_houses.items():
        events.append({"house": house, "start": start_date.isoformat(), "end": end.isoformat()})

    return sorted(events, key=lambda e: (e["start"], e["house"]))
