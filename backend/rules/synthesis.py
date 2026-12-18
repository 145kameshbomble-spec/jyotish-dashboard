"""Combines house + house-lord + karaka + relevant varga + Shadbala strength, plus any
active yogas/doshas tagged to a life area, into one summary per life area - rather than
just listing isolated rule texts, per the "synthesis" requirement.
"""
from __future__ import annotations

from backend.engine.core import SIGNS

from .engine import active_rule_ids_by_life_area, evaluate_doshas, evaluate_yogas
from .facts import build_facts, relative_shadbala_rank

_RANK_SCORE = {"weak": -1, "average": 0, "strong": 1}

AREA_CONFIG = {
    "career": {"title_en": "Career", "title_hi": "कर्म-क्षेत्र", "houses": [10], "karakas": ["Sun", "Saturn"], "varga": "D10"},
    "wealth": {"title_en": "Wealth", "title_hi": "धन", "houses": [2, 11], "karakas": ["Jupiter"], "varga": "D2"},
    "marriage": {"title_en": "Marriage", "title_hi": "विवाह", "houses": [7], "karakas": ["Venus", "Jupiter"], "varga": "D9"},
    "health": {"title_en": "Health", "title_hi": "स्वास्थ्य", "houses": [1, 6, 8], "karakas": ["Sun", "Mars"], "varga": "D1"},
    "children": {"title_en": "Children", "title_hi": "संतान", "houses": [5], "karakas": ["Jupiter"], "varga": "D7"},
    "education": {"title_en": "Education", "title_hi": "शिक्षा", "houses": [4, 5], "karakas": ["Mercury"], "varga": "D4"},
    "family": {"title_en": "Family", "title_hi": "परिवार", "houses": [2, 4], "karakas": ["Moon"], "varga": "D1"},
    "spirituality": {"title_en": "Spirituality", "title_hi": "आध्यात्मिकता", "houses": [9, 12], "karakas": ["Jupiter"], "varga": "D1"},
}


def _varga_support(chart: dict, division: str, karaka: str) -> bool:
    varga = chart["divisional_charts"].get(division)
    if not varga or karaka not in varga["planets"]:
        return False
    lagna_index = SIGNS.index(varga["lagna"])
    planet_index = SIGNS.index(varga["planets"][karaka])
    house = (planet_index - lagna_index) % 12 + 1
    return house in (1, 4, 5, 7, 9, 10)


def _rating(score: float) -> str:
    if score >= 0.5:
        return "strong"
    if score <= -0.5:
        return "weak"
    return "moderate"


def life_area_summary(chart: dict, area: str) -> dict:
    config = AREA_CONFIG[area]
    facts = build_facts(chart)
    shadbala = chart["shadbala"]
    statuses = chart["planet_status"]

    house_lords = sorted({facts["house_lord"][h] for h in config["houses"]})
    karakas = config["karakas"]
    contributing = sorted(set(house_lords) | set(karakas))

    strengths = [shadbala[p]["rupas"] for p in contributing if p in shadbala]
    avg_strength = sum(strengths) / len(strengths) if strengths else 0.0
    rank_scores = [_RANK_SCORE[relative_shadbala_rank(chart, p)] for p in contributing if p in shadbala]
    avg_rank_score = sum(rank_scores) / len(rank_scores) if rank_scores else 0.0

    supporting: list[str] = []
    challenging: list[str] = []

    for planet in contributing:
        afflictions = statuses.get(planet, {}).get("afflictions", [])
        if afflictions:
            challenging.append(f"{planet} ({', '.join(afflictions)})")
        elif planet in shadbala and relative_shadbala_rank(chart, planet) == "strong":
            supporting.append(f"{planet} is relatively strong in this chart's Shadbala ranking")

    varga_hits = [k for k in karakas if _varga_support(chart, config["varga"], k)]
    if varga_hits:
        supporting.append(f"{', '.join(varga_hits)} well placed in {config['varga']}")

    yogas = evaluate_yogas(chart)
    doshas = evaluate_doshas(chart)
    by_area = active_rule_ids_by_life_area(yogas, doshas)
    rule_ids = by_area.get(area, [])
    active_yoga_ids = [r["id"] for r in yogas if r["status"] == "present" and area in r["life_areas"]]
    active_dosha_ids = [r["id"] for r in doshas if r["status"] == "present" and area in r["life_areas"]]

    score = avg_rank_score - 0.5 * len(challenging) + 0.4 * len(varga_hits) + 0.3 * len(active_yoga_ids) - 0.3 * len(active_dosha_ids)
    rating = _rating(score)

    summary_en = (
        f"{config['title_en']} shows {rating} promise from the chart: "
        f"{', '.join(contributing)} ({'house lord' if len(house_lords) else ''}"
        f"{' and ' if house_lords and karakas else ''}{'karaka' if karakas else ''}) "
        f"rank {'above' if avg_rank_score > 0 else 'below' if avg_rank_score < 0 else 'at'} average "
        f"among this chart's grahas (avg {avg_strength:.2f} Shadbala rupas on the current provisional scale)"
        f"{f', supported by {len(active_yoga_ids)} classical yoga(s)' if active_yoga_ids else ''}"
        f"{f'; {len(challenging)} affliction(s) temper this' if challenging else ''}."
    )
    summary_hi = (
        f"{config['title_hi']} कुंडली के अनुसार {('मजबूत' if rating=='strong' else 'मध्यम' if rating=='moderate' else 'सीमित')} संभावना दर्शाता है: "
        f"{', '.join(contributing)} का औसत बल {avg_strength:.1f} रूपा है"
        f"{f', {len(active_yoga_ids)} शास्त्रीय योग इसे समर्थन देते हैं' if active_yoga_ids else ''}"
        f"{f'; {len(challenging)} पीड़ाएं इसे संतुलित करती हैं' if challenging else ''}।"
    )

    return {
        "area": area, "title_en": config["title_en"], "title_hi": config["title_hi"],
        "strength_rating": rating, "strength_score": round(score, 2),
        "summary_en": summary_en, "summary_hi": summary_hi,
        "supporting_factors": supporting, "challenging_factors": challenging,
        "rule_ids": rule_ids,
    }


def all_life_areas(chart: dict) -> dict:
    return {area: life_area_summary(chart, area) for area in AREA_CONFIG}
