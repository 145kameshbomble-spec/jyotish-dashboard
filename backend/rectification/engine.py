"""Scores candidate birth times across a window against a list of dated life events.

For each candidate minute the engine recomputes the parts of the chart that actually
move within an hour - the lagna (and with it every house, so every house lord), the D9
and D10 lagnas, and the Vimshottari dasha balance (the Moon travels ~0.5 deg/hour, and
the balance is proportional to its position inside the birth nakshatra, so an hour can
shift a mahadasha by months). The slower grahas' own positions barely change inside the
window, so they are sampled once.

A candidate scores when the dasha lord running at an event's date is a lord of, or
karaka for, that event's houses *as counted from that candidate's lagna*, and when the
slow transits of that date touch those same houses. Nothing here overwrites the user's
stated birth time - the caller is handed ranked candidates and chooses.
"""
from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from backend.engine.core import (
    SIGN_LORDS, SIGNS, get_lagna, historical_utc_offset, julian_day_utc,
    nakshatra_for, sidereal_longitudes, sign_index, varga_sign, vimshottari_dasha,
)
from backend.forecast.daily_positions import positions_on

from .events import EVENT_TYPES

# Jupiter/Saturn full aspects, as used elsewhere in the codebase.
_SLOW_TRANSIT_ASPECTS = {"Jupiter": (5, 9), "Saturn": (3, 10)}

SCORE_MAHADASHA_LORD = 2.0
SCORE_ANTARDASHA_LORD = 1.5
SCORE_KARAKA_PERIOD = 1.0
SCORE_SLOW_TRANSIT = 1.0

SOURCE = {"text": "Standard Parashari house/karaka significations for event timing", "chapter": None, "verse": None}


def _candidate_times(birth_date: date, window_start: str, window_end: str, step_minutes: int) -> list[datetime]:
    start_h, start_m = (int(part) for part in window_start.split(":"))
    end_h, end_m = (int(part) for part in window_end.split(":"))
    start = datetime(birth_date.year, birth_date.month, birth_date.day, start_h, start_m)
    end = datetime(birth_date.year, birth_date.month, birth_date.day, end_h, end_m)
    if end < start:
        raise ValueError("window_end must be at or after window_start")
    times, cursor = [], start
    while cursor <= end:
        times.append(cursor)
        cursor += timedelta(minutes=step_minutes)
    return times


def _houses_touched_by_slow_transits(transit_positions: dict, lagna_sign_idx: int) -> set[int]:
    touched: set[int] = set()
    for planet, extra_aspects in _SLOW_TRANSIT_ASPECTS.items():
        house = (sign_index(transit_positions[planet]["longitude"]) - lagna_sign_idx) % 12 + 1
        touched.add(house)
        touched.add(((house - 1 + 6) % 12) + 1)
        for offset in extra_aspects:
            touched.add(((house - 1 + offset - 1) % 12) + 1)
    return touched


def _lords_of(houses: list[int], lagna_sign_idx: int) -> set[str]:
    return {SIGN_LORDS[(lagna_sign_idx + house - 1) % 12] for house in houses}


def _active_lords(dasha: dict, moment: datetime) -> tuple[str | None, str | None]:
    for maha in dasha["mahadashas"]:
        maha_start = datetime.fromisoformat(maha["start"])
        maha_end = datetime.fromisoformat(maha["end"])
        if maha_start <= moment <= maha_end:
            for antar in maha["antardashas"]:
                if datetime.fromisoformat(antar["start"]) <= moment <= datetime.fromisoformat(antar["end"]):
                    return maha["lord"], antar["lord"]
            return maha["lord"], None
    return None, None


def _score_candidate(candidate_local: datetime, zone, latitude: float, longitude: float,
                     life_events: list[dict], transit_cache: dict, year_days: float) -> dict:
    birth_utc, _offset, _zone_name = historical_utc_offset(candidate_local, zone)
    jd_ut = julian_day_utc(birth_utc)

    lagna = get_lagna(jd_ut, latitude, longitude)
    lagna_sign_idx = lagna["sign_index"]
    moon_longitude = sidereal_longitudes(jd_ut)["Moon"]["longitude"]
    dasha = vimshottari_dasha(moon_longitude, birth_utc, year_days)

    total = 0.0
    per_event = []
    for life_event in life_events:
        config = EVENT_TYPES[life_event["type"]]
        event_date = date.fromisoformat(life_event["date"])
        moment = datetime(event_date.year, event_date.month, event_date.day, 12, 0, tzinfo=timezone.utc)

        maha_lord, antar_lord = _active_lords(dasha, moment)
        house_lords = _lords_of(config["houses"], lagna_sign_idx)
        karakas = set(config["karakas"])

        score = 0.0
        reasons_en, reasons_hi = [], []
        if maha_lord and maha_lord in house_lords:
            score += SCORE_MAHADASHA_LORD
            reasons_en.append(f"{maha_lord} mahadasha ruled a relevant house")
            reasons_hi.append(f"{maha_lord} महादशा ने संबंधित भाव का स्वामित्व किया")
        if antar_lord and antar_lord in house_lords:
            score += SCORE_ANTARDASHA_LORD
            reasons_en.append(f"{antar_lord} antardasha ruled a relevant house")
            reasons_hi.append(f"{antar_lord} अंतर्दशा ने संबंधित भाव का स्वामित्व किया")
        if (maha_lord in karakas) or (antar_lord in karakas):
            score += SCORE_KARAKA_PERIOD
            reasons_en.append("a karaka for this event was running")
            reasons_hi.append("इस घटना का कारक ग्रह सक्रिय था")

        touched = transit_cache.setdefault(
            (life_event["date"], lagna_sign_idx),
            _houses_touched_by_slow_transits(transit_cache["positions"][life_event["date"]], lagna_sign_idx),
        )
        if touched & set(config["houses"]):
            score += SCORE_SLOW_TRANSIT
            reasons_en.append("Jupiter/Saturn transit touched a relevant house")
            reasons_hi.append("गुरु/शनि का गोचर संबंधित भाव पर था")

        total += score
        per_event.append({
            "type": life_event["type"], "date": life_event["date"],
            "label_en": config["label_en"], "label_hi": config["label_hi"],
            "score": round(score, 2),
            "mahadasha_lord": maha_lord, "antardasha_lord": antar_lord,
            "reasons_en": reasons_en, "reasons_hi": reasons_hi,
        })

    return {
        "time": candidate_local.strftime("%H:%M"),
        "score": round(total, 2),
        "lagna_sign": lagna["sign"],
        "lagna_degree": round(lagna["degree"], 2),
        "d9_lagna": SIGNS[varga_sign(lagna["longitude"], 9)],
        "d10_lagna": SIGNS[varga_sign(lagna["longitude"], 10)],
        "moon_nakshatra": nakshatra_for(moon_longitude)["name"],
        "first_mahadasha_lord": dasha["mahadashas"][0]["lord"],
        "events": per_event,
    }


def _confidence(candidates: list[dict]) -> dict:
    """How much the best candidate actually stands out. A window where everything scores
    the same carries no information, and the result says so rather than implying one
    minute is special."""
    scores = [c["score"] for c in candidates]
    best = max(scores)
    spread = best - min(scores)
    tied = sum(1 for s in scores if s == best)

    if spread == 0:
        level = "none"
        note_en = "Every candidate time in this window scores the same against these events, so they do not distinguish a birth time. Adding more events, or events of different kinds, would help."
        note_hi = "इस अवधि के सभी संभावित समय इन घटनाओं के विरुद्ध समान अंक पाते हैं, अतः ये जन्म समय में अंतर नहीं कर पाते। अधिक घटनाएं, या भिन्न प्रकार की घटनाएं जोड़ने से सहायता मिलेगी।"
    elif tied > len(candidates) / 2:
        level = "low"
        note_en = "A large share of the window ties at the top score, so these events narrow the time only a little."
        note_hi = "इस अवधि का बड़ा हिस्सा शीर्ष अंक पर बराबर है, अतः ये घटनाएं समय को बहुत कम सीमित करती हैं।"
    elif spread >= 3:
        level = "moderate"
        note_en = "The leading candidates separate clearly from the rest of the window on these events. This is still an indication to weigh against your own recollection, not a correction."
        note_hi = "इन घटनाओं के आधार पर अग्रणी समय शेष अवधि से स्पष्ट रूप से अलग हैं। फिर भी यह आपकी अपनी स्मृति के साथ तौलने योग्य संकेत है, कोई सुधार नहीं।"
    else:
        level = "low"
        note_en = "The candidates separate only slightly on these events, so treat the ranking as a weak indication."
        note_hi = "इन घटनाओं पर संभावित समय बहुत थोड़ा ही अलग होते हैं, अतः इस क्रम को एक कमजोर संकेत मानें।"

    return {"level": level, "best_score": best, "score_spread": round(spread, 2), "tied_at_best": tied,
            "note_en": note_en, "note_hi": note_hi}


def _signature(candidate: dict) -> tuple:
    """What actually distinguishes one candidate chart from another."""
    return (candidate["lagna_sign"], candidate["d9_lagna"], candidate["d10_lagna"],
            candidate["moon_nakshatra"], candidate["first_mahadasha_lord"])


def _distinct_candidates(scored: list[dict], limit: int) -> list[dict]:
    """Adjacent minutes usually produce the identical chart, so ranking raw minutes
    hands back three versions of the same answer. Group by what actually differs, keep
    the best-scoring minute of each group, and report the time span that group covers."""
    groups: dict[tuple, list[dict]] = {}
    for candidate in scored:
        groups.setdefault(_signature(candidate), []).append(candidate)

    representatives = []
    for members in groups.values():
        best = max(members, key=lambda c: (c["score"], -members.index(c)))
        times = sorted(member["time"] for member in members)
        representative = dict(best)
        representative["time_range"] = {"from": times[0], "to": times[-1], "minutes": len(times)}
        representatives.append(representative)

    return sorted(representatives, key=lambda c: (-c["score"], c["time_range"]["from"]))[:limit]


def _differences(top: list[dict]) -> list[dict]:
    """Which readings actually differ between the shortlisted times."""
    fields = [
        ("lagna_sign", "Lagna sign", "लग्न राशि"),
        ("d9_lagna", "D9 (Navamsha) lagna", "D9 (नवांश) लग्न"),
        ("d10_lagna", "D10 (Dashamsha) lagna", "D10 (दशांश) लग्न"),
        ("moon_nakshatra", "Moon nakshatra", "चंद्र नक्षत्र"),
        ("first_mahadasha_lord", "Mahadasha running at birth", "जन्म के समय चलने वाली महादशा"),
    ]
    out = []
    for key, label_en, label_hi in fields:
        values = {candidate["time"]: candidate[key] for candidate in top}
        out.append({
            "field": key, "label_en": label_en, "label_hi": label_hi,
            "values": values, "differs": len(set(values.values())) > 1,
        })
    return out


def rectify(birth_date: date, window_start: str, window_end: str, latitude: float, longitude: float,
            timezone_name: str, life_events: list[dict], step_minutes: int = 1,
            year_days: float = 365.25) -> dict:
    if not life_events:
        raise ValueError("at least one life event is needed to rectify a birth time")
    for life_event in life_events:
        if life_event["type"] not in EVENT_TYPES:
            raise ValueError(f"unknown event type: {life_event['type']}")

    zone = ZoneInfo(timezone_name)
    candidates_times = _candidate_times(birth_date, window_start, window_end, step_minutes)

    # Transit positions depend only on the event date, not on the candidate minute.
    transit_cache: dict = {"positions": {
        life_event["date"]: positions_on(date.fromisoformat(life_event["date"]))
        for life_event in life_events
    }}

    scored = [
        _score_candidate(candidate, zone, latitude, longitude, life_events, transit_cache, year_days)
        for candidate in candidates_times
    ]
    top = _distinct_candidates(scored, limit=3)

    return {
        "window": {"start": window_start, "end": window_end, "step_minutes": step_minutes,
                   "candidates_evaluated": len(scored)},
        "top_candidates": top,
        "confidence": _confidence(scored),
        "readings_that_differ": _differences(top),
        "max_possible_score_per_event": SCORE_MAHADASHA_LORD + SCORE_ANTARDASHA_LORD + SCORE_KARAKA_PERIOD + SCORE_SLOW_TRANSIT,
        "source": SOURCE,
        "source_status": "needs_review",
        "note_en": "These are suggestions ranked against the events you supplied. Your recorded birth time is never changed automatically - compare these with what you know and decide yourself.",
        "note_hi": "ये आपके द्वारा दी गई घटनाओं के आधार पर क्रमबद्ध सुझाव हैं। आपका दर्ज जन्म समय स्वतः कभी नहीं बदला जाता - इन्हें अपनी जानकारी से मिलाकर स्वयं निर्णय लें।",
    }
