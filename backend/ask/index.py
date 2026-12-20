"""Flattens a computed chart (plus optional forecast) into a list of retrievable facts.

Every fact carries the text the engine already produced, the source that text came
with, and tags for matching. Nothing here writes new astrological claims - the answer
engine can only ever hand back text that some rule, reading, remedy or forecast
already generated, which is what keeps "answers only from the chart data" true rather
than aspirational.
"""
from __future__ import annotations

from backend.rules.synthesis import AREA_CONFIG

AREA_TAGS = {
    "career": ["career", "job", "work", "profession", "promotion", "business", "नौकरी", "करियर", "काम", "व्यवसाय"],
    "wealth": ["wealth", "money", "income", "finance", "financial", "savings", "rich", "धन", "पैसा", "आय", "संपत्ति"],
    "marriage": ["marriage", "marry", "spouse", "partner", "wedding", "relationship", "विवाह", "शादी", "जीवनसाथी"],
    "health": ["health", "illness", "disease", "body", "energy", "fitness", "स्वास्थ्य", "बीमारी", "सेहत"],
    "children": ["children", "child", "kids", "progeny", "संतान", "बच्चे"],
    "education": ["education", "study", "studies", "exam", "learning", "degree", "शिक्षा", "पढ़ाई", "परीक्षा"],
    "family": ["family", "mother", "father", "home", "parents", "परिवार", "माता", "पिता", "घर"],
    "spirituality": ["spiritual", "spirituality", "dharma", "religion", "meditation", "आध्यात्म", "धर्म", "साधना"],
}

PLANET_TAGS = {
    "Sun": ["sun", "surya", "सूर्य"], "Moon": ["moon", "chandra", "चंद्र", "चंद्रमा"],
    "Mars": ["mars", "mangal", "मंगल"], "Mercury": ["mercury", "budh", "बुध"],
    "Jupiter": ["jupiter", "guru", "brihaspati", "गुरु", "बृहस्पति"],
    "Venus": ["venus", "shukra", "शुक्र"], "Saturn": ["saturn", "shani", "शनि"],
    "Rahu": ["rahu", "राहु"], "Ketu": ["ketu", "केतु"],
}

TOPIC_TAGS = {
    "remedy": ["remedy", "remedies", "mantra", "gemstone", "donate", "daan", "fast", "upay", "उपाय", "मंत्र", "रत्न", "दान"],
    "timing": ["when", "timing", "month", "year", "period", "dasha", "future", "ahead", "कब", "समय", "दशा", "भविष्य"],
    "dosha": ["dosha", "manglik", "kaal sarp", "sade sati", "दोष", "मांगलिक", "कालसर्प", "साढ़े साती"],
    "yoga": ["yoga", "raja yoga", "combination", "योग", "राजयोग"],
    "strength": ["strong", "strength", "weak", "shadbala", "बल", "मजबूत", "कमजोर"],
    "planet_position": ["where", "placed", "sign", "house", "nakshatra", "कहाँ", "स्थित", "राशि", "भाव", "नक्षत्र"],
}


def _fact(fact_id, category, text_en, text_hi, source, source_status, tags):
    return {
        "id": fact_id, "category": category,
        "text_en": text_en, "text_hi": text_hi,
        "source": source, "source_status": source_status,
        "tags": sorted(set(tags)),
    }


def build_fact_index(chart: dict, forecast: dict | None = None) -> list[dict]:
    facts: list[dict] = []
    general_source = {"text": "Computed from this chart", "chapter": None, "verse": None}

    # --- planet placements -------------------------------------------------
    for planet in chart.get("planets", []):
        name = planet["name"]
        facts.append(_fact(
            f"placement.{name}", "placement",
            f"{name} is in {planet['sign']} at {planet['degree']:.2f}°, in house {planet['house']}, "
            f"nakshatra {planet['nakshatra']} (pada {planet['pada']}), dignity {planet['dignity']}"
            f"{', retrograde' if planet['retrograde'] else ''}.",
            f"{name} {planet['sign']} राशि में {planet['degree']:.2f}° पर, भाव {planet['house']} में, "
            f"नक्षत्र {planet['nakshatra']} (चरण {planet['pada']}), स्थिति {planet['dignity']}"
            f"{', वक्री' if planet['retrograde'] else ''}।",
            general_source, "computed",
            PLANET_TAGS.get(name, [name.lower()]) + ["planet_position", f"house_{planet['house']}"],
        ))

    # --- lagna / moon ------------------------------------------------------
    if chart.get("lagna"):
        facts.append(_fact(
            "lagna", "placement",
            f"The lagna (ascendant) is {chart['lagna']['sign']} at {chart['lagna']['degree']:.2f}°.",
            f"लग्न {chart['lagna']['sign']} राशि में {chart['lagna']['degree']:.2f}° पर है।",
            general_source, "computed", ["lagna", "ascendant", "planet_position", "लग्न"],
        ))

    # --- life areas --------------------------------------------------------
    for area, data in (chart.get("life_areas") or {}).items():
        facts.append(_fact(
            f"life_area.{area}", "life_area",
            data["summary_en"], data["summary_hi"],
            general_source, "needs_review",
            AREA_TAGS.get(area, [area]) + [area, "strength"],
        ))
        for index, (factor_en, factor_hi) in enumerate(zip(data.get("supporting_factors_en", []),
                                                           data.get("supporting_factors_hi", []))):
            facts.append(_fact(
                f"life_area.{area}.supporting.{index}", "life_area_factor",
                f"Supporting {data['title_en']}: {factor_en}",
                f"{data['title_hi']} के लिए सहायक: {factor_hi}",
                general_source, "needs_review", AREA_TAGS.get(area, [area]) + [area],
            ))
        for index, (factor_en, factor_hi) in enumerate(zip(data.get("challenging_factors_en", []),
                                                           data.get("challenging_factors_hi", []))):
            facts.append(_fact(
                f"life_area.{area}.challenging.{index}", "life_area_factor",
                f"Needing attention in {data['title_en']}: {factor_en}",
                f"{data['title_hi']} में ध्यान देने योग्य: {factor_hi}",
                general_source, "needs_review", AREA_TAGS.get(area, [area]) + [area],
            ))

    # --- yogas and doshas --------------------------------------------------
    for rule in (chart.get("yogas") or []) + (chart.get("doshas") or []):
        if rule["status"] == "absent":
            continue
        tags = [rule["category"], rule["id"]] + list(rule.get("tags", [])) + list(rule.get("life_areas", []))
        for area in rule.get("life_areas", []):
            tags += AREA_TAGS.get(area, [])
        tags += TOPIC_TAGS["dosha"] if rule["category"] == "dosha" else TOPIC_TAGS["yoga"]
        facts.append(_fact(
            f"rule.{rule['id']}", rule["category"],
            f"{rule['id'].replace('_', ' ')} ({rule['status']}): {rule['result_en']}",
            f"{rule['id'].replace('_', ' ')} ({rule['status']}): {rule['result_hi']}",
            rule["source"], rule["source_status"], tags,
        ))

    # --- remedies ----------------------------------------------------------
    for card in ((chart.get("remedies") or {}).get("planets") or []):
        tiers_en = "; ".join(tier["remedy_en"] for tier in card["tiers"])
        tiers_hi = "; ".join(tier["remedy_hi"] for tier in card["tiers"])
        facts.append(_fact(
            f"remedy.{card['planet']}", "remedy",
            f"For {card['planet']} ({card['action']}): {card['reason_en']} Suggested: {tiers_en}",
            f"{card['planet']} के लिए ({card['action']}): {card['reason_hi']} सुझाव: {tiers_hi}",
            card["source"], card["source_status"],
            PLANET_TAGS.get(card["planet"], []) + TOPIC_TAGS["remedy"] + ["remedy"],
        ))

    # --- dasha -------------------------------------------------------------
    mahadashas = (chart.get("dasha") or {}).get("mahadashas") or []
    if mahadashas:
        current = mahadashas[0]
        facts.append(_fact(
            "dasha.current", "dasha",
            f"The chart begins in {current['lord']} mahadasha ({current['start'][:10]} to {current['end'][:10]}).",
            f"कुंडली {current['lord']} महादशा से आरंभ होती है ({current['start'][:10]} से {current['end'][:10]})।",
            general_source, "computed", TOPIC_TAGS["timing"] + ["dasha"],
        ))

    # --- forecast ----------------------------------------------------------
    if forecast:
        for area, months in (forecast.get("areas") or {}).items():
            for entry in months[:12]:
                reasons_en = "; ".join(entry.get("reasons_en", []))
                reasons_hi = "; ".join(entry.get("reasons_hi", []))
                facts.append(_fact(
                    f"forecast.{area}.{entry['month']}", "forecast",
                    f"{entry['month']} for {AREA_CONFIG[area]['title_en']}: {entry['label']} (score {entry['score']}). {reasons_en}",
                    f"{entry['month']} - {AREA_CONFIG[area]['title_hi']}: {entry['label']} (अंक {entry['score']})। {reasons_hi}",
                    general_source, "needs_review",
                    AREA_TAGS.get(area, [area]) + TOPIC_TAGS["timing"] + [area, entry["month"]],
                ))

    return facts
