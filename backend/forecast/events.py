"""Sign ingress dates, retrograde/direct stations, and nakshatra changes, found by
scanning a daily-sampled position series and detecting day-to-day transitions."""
from __future__ import annotations

from datetime import date, datetime

from backend.engine.core import NAKSHATRAS, SIGNS, nakshatra_for, sign_index

from .daily_positions import GRAHAS, SLOW_GRAHAS, positions_series

# Rahu/Ketu are always retrograde by convention in this engine (see engine/core.py) -
# they have no direct/retrograde station to detect.
_STATION_ELIGIBLE = tuple(p for p in GRAHAS if p not in ("Rahu", "Ketu"))


def sign_ingresses(start: date, end: date, ayanamsa: str = "lahiri", node_type: str = "mean", planets=GRAHAS) -> list[dict]:
    series = positions_series(start, end, ayanamsa, node_type)
    events = []
    previous_sign = {}
    for day, positions in series:
        for planet in planets:
            sign = sign_index(positions[planet]["longitude"])
            if planet in previous_sign and sign != previous_sign[planet]:
                events.append({
                    "planet": planet, "date": day.isoformat(),
                    "from_sign": SIGNS[previous_sign[planet]], "to_sign": SIGNS[sign],
                })
            previous_sign[planet] = sign
    return events


def stations(start: date, end: date, ayanamsa: str = "lahiri", node_type: str = "mean", planets=_STATION_ELIGIBLE) -> list[dict]:
    series = positions_series(start, end, ayanamsa, node_type)
    events = []
    previous_retrograde = {}
    for day, positions in series:
        for planet in planets:
            retrograde = positions[planet]["speed"] < 0
            if planet in previous_retrograde and retrograde != previous_retrograde[planet]:
                events.append({
                    "planet": planet, "date": day.isoformat(),
                    "type": "retrograde_station" if retrograde else "direct_station",
                })
            previous_retrograde[planet] = retrograde
    return events


def nakshatra_changes(start: date, end: date, ayanamsa: str = "lahiri", node_type: str = "mean", planets=SLOW_GRAHAS) -> list[dict]:
    series = positions_series(start, end, ayanamsa, node_type)
    events = []
    previous_nak = {}
    for day, positions in series:
        for planet in planets:
            nak = nakshatra_for(positions[planet]["longitude"])["index"]
            if planet in previous_nak and nak != previous_nak[planet]:
                events.append({
                    "planet": planet, "date": day.isoformat(),
                    "from_nakshatra": _nak_name(previous_nak[planet]),
                    "to_nakshatra": _nak_name(nak),
                })
            previous_nak[planet] = nak
    return events


def _nak_name(index: int) -> str:
    return NAKSHATRAS[index]


def dasha_changes(chart: dict, start: date, end: date) -> list[dict]:
    """Mahadasha and antardasha start dates that fall within [start, end] - the Moon
    changes sign roughly every 2.5 days, far too often to belong in a "key dates" list
    next to ingresses of the slower grahas, but a dasha change is exactly the kind of
    date a monthly/yearly forecast should call out."""
    events = []
    for maha in chart["dasha"]["mahadashas"]:
        maha_date = datetime.fromisoformat(maha["start"]).date()
        if start <= maha_date <= end:
            events.append({"type": "mahadasha_change", "date": maha_date.isoformat(), "lord": maha["lord"]})
        for antar in maha["antardashas"]:
            antar_date = datetime.fromisoformat(antar["start"]).date()
            if start <= antar_date <= end:
                events.append({"type": "antardasha_change", "date": antar_date.isoformat(), "lord": antar["lord"]})
    return events


def all_events(start: date, end: date, ayanamsa: str = "lahiri", node_type: str = "mean", chart: dict | None = None) -> dict:
    result = {
        "sign_ingresses": [e for e in sign_ingresses(start, end, ayanamsa, node_type) if e["planet"] != "Moon"],
        "stations": stations(start, end, ayanamsa, node_type),
        "nakshatra_changes": nakshatra_changes(start, end, ayanamsa, node_type),
    }
    if chart is not None:
        result["dasha_changes"] = dasha_changes(chart, start, end)
    return result
