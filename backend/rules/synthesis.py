"""Combines house + house-lord + karaka + planets in/aspecting the house + relevant
varga + Shadbala/Ashtakavarga strength, plus any active yogas/doshas tagged to a life
area, into one summary per life area - rather than just listing isolated rule texts,
per the "synthesis" requirement.
"""
from __future__ import annotations

from backend.engine.core import SIGNS

from .engine import active_rule_ids_by_life_area, evaluate_doshas, evaluate_yogas
from .facts import build_facts, planets_in_house, relative_shadbala_rank
from .readings import PLANET_NAME_HI

_RANK_SCORE = {"weak": -1, "average": 0, "strong": 1}
_BENEFIC_ROLES = {"yogakaraka", "benefic"}
_MALEFIC_ROLES = {"malefic", "maraka", "badhaka"}

# docs/PRINCIPLES.md: health, legal and money topics carry a note to consult a
# qualified professional. These are the areas that attract those kinds of decisions.
PROFESSIONAL_ADVICE_AREAS = {"health", "wealth"}
PROFESSIONAL_ADVICE_EN = {
    "health": "This is a traditional reading, not medical advice. For anything concerning your health, please consult a qualified doctor.",
    "wealth": "This is a traditional reading, not financial advice. For money decisions, please consult a qualified financial professional.",
}
PROFESSIONAL_ADVICE_HI = {
    "health": "यह एक पारंपरिक विश्लेषण है, चिकित्सीय सलाह नहीं। स्वास्थ्य से जुड़े किसी भी विषय के लिए कृपया किसी योग्य चिकित्सक से परामर्श करें।",
    "wealth": "यह एक पारंपरिक विश्लेषण है, वित्तीय सलाह नहीं। धन संबंधी निर्णयों के लिए कृपया किसी योग्य वित्तीय विशेषज्ञ से परामर्श करें।",
}

_AFFLICTION_HI = {
    "combustion": "अस्त", "planetary_war": "ग्रह युद्ध", "debilitation": "नीचस्थ",
}


def _planet_hi(planet: str) -> str:
    return PLANET_NAME_HI.get(planet, planet)
# Commonly cited Ashtakavarga SAV benchmarks (bindus out of a possible 8 per planet x 7
# planets = 56 max per sign): 28+ is widely read as strong, below 25 as weak.
_SAV_STRONG, _SAV_WEAK = 28, 20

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


def _occupants_and_aspecters(facts: dict, houses: list[int], exclude: set[str]) -> tuple[list[dict], list[dict]]:
    """Planets (other than the house lords/karakas already counted) that sit in or
    aspect any of this area's houses, split into benefic-role / malefic-role. Each
    entry carries both languages, since these strings end up in the UI."""
    benefics, malefics = [], []
    seen = set()
    for house in houses:
        occupants = [(p, "occupies", house) for p in planets_in_house(facts, house)]
        aspecters = [(p, "aspects", house) for p in facts["aspects_on_house"][house]]
        for planet, relation, house_number in occupants + aspecters:
            if planet in exclude or planet in seen:
                continue
            seen.add(planet)
            role = facts["functional_nature"].get(planet, {}).get("role", "neutral")
            if role in _BENEFIC_ROLES:
                bucket, role_en, role_hi = benefics, "functional benefic", "कार्यात्मक शुभ"
            elif role in _MALEFIC_ROLES:
                bucket, role_en, role_hi = malefics, "functional malefic", "कार्यात्मक अशुभ"
            else:
                continue
            relation_en = "occupies" if relation == "occupies" else "aspects"
            relation_hi = "में स्थित है" if relation == "occupies" else "पर दृष्टि डालता है"
            bucket.append({
                "en": f"{planet} {relation_en} house {house_number} ({role_en})",
                "hi": f"{_planet_hi(planet)} भाव {house_number} {relation_hi} ({role_hi})",
            })
    return benefics, malefics


def _sav_strength(chart: dict, houses: list[int]) -> tuple[float, list[int]]:
    sav = chart["ashtakavarga"]["sav"]
    house_sign = {h["house"]: h["sign"] for h in chart["houses"]["whole_sign"]}
    bindus = [sav[SIGNS.index(house_sign[h])] for h in houses]
    return (sum(bindus) / len(bindus) if bindus else 0.0), bindus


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

    supporting: list[dict] = []
    challenging: list[dict] = []
    affliction_count = 0

    for planet in contributing:
        afflictions = statuses.get(planet, {}).get("afflictions", [])
        if afflictions:
            afflictions_hi = ", ".join(_AFFLICTION_HI.get(a, a) for a in afflictions)
            challenging.append({
                "en": f"{planet} ({', '.join(afflictions)})",
                "hi": f"{_planet_hi(planet)} ({afflictions_hi})",
            })
            affliction_count += 1
        elif planet in shadbala and relative_shadbala_rank(chart, planet) == "strong":
            supporting.append({
                "en": f"{planet} is relatively strong in this chart's Shadbala ranking",
                "hi": f"{_planet_hi(planet)} इस कुंडली के षड्बल क्रम में तुलनात्मक रूप से बलवान है",
            })

    varga_hits = [k for k in karakas if _varga_support(chart, config["varga"], k)]
    if varga_hits:
        supporting.append({
            "en": f"{', '.join(varga_hits)} well placed in {config['varga']}",
            "hi": f"{', '.join(_planet_hi(k) for k in varga_hits)} {config['varga']} में अच्छी स्थिति में है",
        })

    benefic_influences, malefic_influences = _occupants_and_aspecters(facts, config["houses"], exclude=set(contributing))
    supporting.extend(benefic_influences)
    challenging.extend(malefic_influences)

    avg_sav, sav_bindus = _sav_strength(chart, config["houses"])
    if avg_sav >= _SAV_STRONG:
        supporting.append({
            "en": f"Ashtakavarga: {avg_sav:.0f} average SAV bindus across this area's house(s) - at or above the common 28-bindu benchmark",
            "hi": f"अष्टकवर्ग: इस क्षेत्र के भावों में औसत {avg_sav:.0f} SAV बिंदु - सामान्यतः उल्लेखित 28-बिंदु मानक पर या उससे ऊपर",
        })
    elif avg_sav <= _SAV_WEAK:
        challenging.append({
            "en": f"Ashtakavarga: {avg_sav:.0f} average SAV bindus across this area's house(s) - below the common 25-bindu benchmark",
            "hi": f"अष्टकवर्ग: इस क्षेत्र के भावों में औसत {avg_sav:.0f} SAV बिंदु - सामान्यतः उल्लेखित 25-बिंदु मानक से नीचे",
        })

    yogas = evaluate_yogas(chart)
    doshas = evaluate_doshas(chart)
    by_area = active_rule_ids_by_life_area(yogas, doshas)
    rule_ids = by_area.get(area, [])
    active_yogas = [r for r in yogas if r["status"] == "present" and area in r["life_areas"]]
    active_doshas = [r for r in doshas if r["status"] == "present" and area in r["life_areas"]]
    related_rules = [
        {"id": r["id"], "status": r["status"], "result_en": r["result_en"], "result_hi": r["result_hi"], "source": r["source"], "source_status": r["source_status"]}
        for r in yogas + doshas if r["id"] in rule_ids
    ]

    # Yoga/dosha contributions are weighted by each rule's own strength_score (from its
    # strength_modifiers) rather than counted flatly, so a weakened yoga (e.g. a
    # combust Budhaditya) contributes less than a fully strong one.
    yoga_weight = sum(r["strength_score"] for r in active_yogas)
    dosha_weight = sum(r["strength_score"] for r in active_doshas)

    benefic_score = min(2.0, 0.15 * len(benefic_influences))
    malefic_score = min(2.0, 0.15 * len(malefic_influences))
    sav_score = 0.3 if avg_sav >= _SAV_STRONG else (-0.3 if avg_sav <= _SAV_WEAK else 0.0)

    score = (
        avg_rank_score
        - 0.5 * affliction_count
        + 0.4 * len(varga_hits)
        + 0.3 * yoga_weight
        - 0.3 * dosha_weight
        + benefic_score - malefic_score
        + sav_score
    )
    rating = _rating(score)

    summary_en = (
        f"{config['title_en']} shows {rating} promise from the chart: "
        f"{', '.join(contributing)} ({'house lord' if len(house_lords) else ''}"
        f"{' and ' if house_lords and karakas else ''}{'karaka' if karakas else ''}) "
        f"rank {'above' if avg_rank_score > 0 else 'below' if avg_rank_score < 0 else 'at'} average "
        f"among this chart's grahas (avg {avg_strength:.2f} Shadbala rupas on the current provisional scale), "
        f"with {avg_sav:.0f} average Ashtakavarga SAV bindus in the relevant house(s)"
        f"{f', supported by {len(active_yogas)} classical yoga(s)' if active_yogas else ''}"
        f"{f'; {len(active_doshas)} dosha(s) noted' if active_doshas else ''}"
        f"{'; other afflictions temper this' if challenging else ''}."
    )
    summary_hi = (
        f"{config['title_hi']} कुंडली के अनुसार {('मजबूत' if rating=='strong' else 'मध्यम' if rating=='moderate' else 'सीमित')} संभावना दर्शाता है: "
        f"{', '.join(_planet_hi(p) for p in contributing)} का औसत बल {avg_strength:.1f} रूपा है, अष्टकवर्ग में औसत {avg_sav:.0f} बिंदु हैं"
        f"{f', {len(active_yogas)} शास्त्रीय योग इसे समर्थन देते हैं' if active_yogas else ''}"
        f"{f'; {len(active_doshas)} दोष चिह्नित हैं' if active_doshas else ''}।"
    )

    return {
        "area": area, "title_en": config["title_en"], "title_hi": config["title_hi"],
        "strength_rating": rating, "strength_score": round(score, 2),
        "summary_en": summary_en, "summary_hi": summary_hi,
        "supporting_factors_en": [f["en"] for f in supporting],
        "supporting_factors_hi": [f["hi"] for f in supporting],
        "challenging_factors_en": [f["en"] for f in challenging],
        "challenging_factors_hi": [f["hi"] for f in challenging],
        "ashtakavarga_sav_bindus": sav_bindus,
        "rule_ids": rule_ids, "related_rules": related_rules,
        "related_planets": contributing,
        "professional_advice_en": PROFESSIONAL_ADVICE_EN.get(area),
        "professional_advice_hi": PROFESSIONAL_ADVICE_HI.get(area),
    }


def all_life_areas(chart: dict) -> dict:
    return {area: life_area_summary(chart, area) for area in AREA_CONFIG}
