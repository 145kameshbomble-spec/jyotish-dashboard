"""Decides, per planet, whether a remedy is warranted (STRENGTHEN / PACIFY / NONE),
then assembles the tiered remedy cards. Gemstones are issued only for STRENGTHEN
(never for a functional malefic), and the free tiers (behavioural, mantra, daan) are
always included whenever a remedy is warranted at all.
"""
from __future__ import annotations

from backend.rules.engine import evaluate_doshas
from backend.rules.facts import relative_shadbala_rank
from backend.rules.readings import PLANET_NAME_HI

from .catalogue import CATALOGUE

GRAHAS = ("Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu")

# Remedial practice (graha shanti: mantra, daan, fasting, gemstones) is attested broadly
# across classical and later Jyotish literature rather than in one citable verse per
# remedy, so every remedy card cites this general source rather than inventing one.
REMEDY_SOURCE = {"text": "Classical and traditional graha-shanti (planetary remedy) practice", "chapter": None, "verse": None}

DOSHA_REMEDY_PLANET = {
    "manglik_dosha": "Mars", "kaal_sarp_dosha": "Rahu", "partial_kaal_sarp_dosha": "Rahu",
    "pitra_dosha": "Sun", "guru_chandal_dosha": "Jupiter", "grahan_dosha": "Moon", "kemadruma_dosha": "Moon",
}


def _current_dasha_end(chart: dict, planet: str) -> str | None:
    for maha in chart["dasha"]["mahadashas"]:
        if maha["lord"] == planet:
            for antar in maha["antardashas"]:
                if antar["lord"] == planet:
                    return antar["end"]
            return maha["end"]
        for antar in maha["antardashas"]:
            if antar["lord"] == planet:
                return antar["end"]
    return None


def decide_action(chart: dict, planet: str) -> str:
    role = chart["functional_nature"].get(planet, {}).get("role", "neutral")
    status = chart["planet_status"].get(planet, {})
    weak = relative_shadbala_rank(chart, planet) == "weak"
    afflicted = bool(status.get("afflictions"))
    active = bool(status.get("active_now"))

    if role in ("yogakaraka", "benefic") and weak:
        return "strengthen"
    if role in ("malefic", "maraka", "badhaka") and (afflicted or active):
        return "pacify"
    return "none"


_AFFLICTION_HI = {"combustion": "अस्त", "planetary_war": "ग्रह युद्ध", "debilitation": "नीचस्थ"}
_ROLE_HI = {"malefic": "कार्यात्मक अशुभ", "maraka": "मारक", "badhaka": "बाधक",
            "benefic": "कार्यात्मक शुभ", "yogakaraka": "योगकारक", "neutral": "सम"}
_DIGNITY_HI = {"exalted": "उच्च", "debilitated": "नीच", "moolatrikona": "मूलत्रिकोण",
               "own": "स्वराशि", "neutral": "सम"}


def _reason(chart: dict, planet: str, action: str) -> dict:
    status = chart["planet_status"].get(planet, {})
    dignity = status.get("dignity", "neutral")
    afflictions = status.get("afflictions", [])
    planet_hi = PLANET_NAME_HI.get(planet, planet)

    if action == "strengthen":
        return {
            "en": f"{planet} is a functional benefic for this chart but ranks relatively weak in its Shadbala (dignity: {dignity}).",
            "hi": f"{planet_hi} इस कुंडली के लिए कार्यात्मक शुभ ग्रह है, परंतु षड्बल में तुलनात्मक रूप से निर्बल है (स्थिति: {_DIGNITY_HI.get(dignity, dignity)})।",
        }

    reasons_en, reasons_hi = [], []
    if afflictions:
        reasons_en.append(f"afflicted by {', '.join(afflictions)}")
        reasons_hi.append(f"{', '.join(_AFFLICTION_HI.get(a, a) for a in afflictions)} से पीड़ित")
    if status.get("active_now"):
        reasons_en.append("currently active in the dasha/antardasha")
        reasons_hi.append("वर्तमान में दशा/अंतर्दशा में सक्रिय")
    role = status.get("role", "malefic")
    return {
        "en": f"{planet} is a functional {role} and is {', '.join(reasons_en) if reasons_en else 'noted for caution'}.",
        "hi": f"{planet_hi} {_ROLE_HI.get(role, role)} है और {', '.join(reasons_hi) if reasons_hi else 'ध्यान देने योग्य'} है।",
    }


def _duration(chart: dict, planet: str) -> dict:
    end = _current_dasha_end(chart, planet)
    if end:
        return {
            "en": f"Through the current dasha/antardasha period, ending {end[:10]}.",
            "hi": f"वर्तमान दशा/अंतर्दशा अवधि तक, जो {end[:10]} को समाप्त होती है।",
        }
    return {
        "en": "Ongoing; revisit at your next chart review.",
        "hi": "निरंतर; अगली कुंडली समीक्षा पर पुनर्विचार करें।",
    }


def remedy_card(chart: dict, planet: str) -> dict | None:
    action = decide_action(chart, planet)
    if action == "none":
        return None
    entry = CATALOGUE[planet]
    tiers = [
        {"tier": 1, "type": "free_behavioural", "difficulty": "easy", "remedy_en": entry["behavioural_en"], "remedy_hi": entry["behavioural_hi"]},
        {
            "tier": 2, "type": "free_mantra", "difficulty": "easy",
            "remedy_en": f"{entry['mantra']['transliteration']} ({entry['mantra']['count']}x), on {entry['mantra']['day_en']}.",
            "remedy_hi": f"{entry['mantra']['devanagari']} ({entry['mantra']['count']} बार), {entry['mantra']['day_hi']} को।",
            "devanagari": entry["mantra"]["devanagari"], "transliteration": entry["mantra"]["transliteration"],
            "meaning_en": entry["mantra"]["meaning_en"], "meaning_hi": entry["mantra"]["meaning_hi"],
            "count": entry["mantra"]["count"],
        },
        {
            "tier": 3, "type": "low_cost", "difficulty": "easy",
            "remedy_en": f"Daan: {entry['daan_en']} {entry['fasting_en']}",
            "remedy_hi": f"दान: {entry['daan_hi']} {entry['fasting_hi']}",
        },
    ]
    if action == "strengthen":
        tiers.append({
            "tier": 4, "type": "optional_gemstone", "difficulty": "moderate",
            "remedy_en": f"{entry['gemstone_en']} - optional. Consult a qualified astrologer/gemologist and try a trial period before committing.",
            "remedy_hi": f"{entry['gemstone_hi']} - वैकल्पिक। प्रतिबद्ध होने से पहले किसी योग्य ज्योतिषी/रत्न-विशेषज्ञ से परामर्श करें और एक परीक्षण अवधि आज़माएं।",
        })
    reason = _reason(chart, planet, action)
    duration = _duration(chart, planet)
    return {
        "planet": planet, "action": action,
        "reason_en": reason["en"], "reason_hi": reason["hi"],
        "duration_en": duration["en"], "duration_hi": duration["hi"],
        "source": REMEDY_SOURCE, "source_status": "needs_review", "tiers": tiers,
    }


def planet_remedies(chart: dict) -> list[dict]:
    cards = (remedy_card(chart, planet) for planet in GRAHAS)
    return [card for card in cards if card is not None]


def dosha_remedies(chart: dict) -> list[dict]:
    results = []
    for dosha in evaluate_doshas(chart):
        if dosha["status"] != "present":
            continue
        planet = DOSHA_REMEDY_PLANET.get(dosha["id"])
        if not planet:
            continue
        entry = CATALOGUE[planet]
        results.append({
            "dosha_id": dosha["id"], "planet": planet,
            "remedy_en": f"{entry['behavioural_en']} {entry['mantra']['transliteration']} ({entry['mantra']['count']}x) on {entry['mantra']['day_en']}. Daan: {entry['daan_en']}",
            "remedy_hi": f"{entry['behavioural_hi']} {entry['mantra']['devanagari']} ({entry['mantra']['count']} बार) {entry['mantra']['day_hi']} को। दान: {entry['daan_hi']}",
            "source": REMEDY_SOURCE, "source_status": "needs_review",
        })
    return results
