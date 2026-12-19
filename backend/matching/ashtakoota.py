"""Ashtakoota: the eight kootas totalling 36 gunas, with the classical Nadi and
Bhakoot cancellations.

Honesty note on sourcing (see docs/PRINCIPLES.md): the nakshatra and rashi tables here
(Varna groups, Tara counts, Yoni animals, Gana, Bhakoot, Nadi) are the standard ones
reproduced in essentially every Jyotish text. Two kootas - Yoni and Vashya - are
classically graded through a full compatibility matrix (4/3/2/1/0 and 2/1/0.5/0
respectively) that is NOT reproduced from memory here. Those two are computed with a
deliberately conservative simplification (identical group scores full marks, a known
antagonistic pair scores zero, everything else scores the neutral middle), and each
carries `simplified: True` plus `source_status: "needs_review"` so the UI and
docs/RULES.md can say exactly which part of the 36 still needs an astrologer's eye.
"""
from __future__ import annotations

from backend.engine.core import NAKSHATRAS, SIGN_LORDS, SIGNS, nakshatra_for, natural_relation, sign_index

MAX_GUNAS = {"varna": 1, "vashya": 2, "tara": 3, "yoni": 4, "graha_maitri": 5, "gana": 6, "bhakoot": 7, "nadi": 8}
TOTAL_MAX = sum(MAX_GUNAS.values())  # 36

# --- Varna: from the Moon sign ---
VARNA_BY_SIGN = {
    "Cancer": "Brahmin", "Scorpio": "Brahmin", "Pisces": "Brahmin",
    "Aries": "Kshatriya", "Leo": "Kshatriya", "Sagittarius": "Kshatriya",
    "Taurus": "Vaishya", "Virgo": "Vaishya", "Capricorn": "Vaishya",
    "Gemini": "Shudra", "Libra": "Shudra", "Aquarius": "Shudra",
}
VARNA_RANK = {"Shudra": 1, "Vaishya": 2, "Kshatriya": 3, "Brahmin": 4}

# --- Vashya: from the Moon sign ---
VASHYA_BY_SIGN = {
    "Aries": "Chatushpada", "Taurus": "Chatushpada", "Sagittarius": "Chatushpada", "Capricorn": "Chatushpada",
    "Gemini": "Manava", "Virgo": "Manava", "Libra": "Manava", "Aquarius": "Manava",
    "Cancer": "Jalachara", "Pisces": "Jalachara",
    "Leo": "Vanachara",
    "Scorpio": "Keeta",
}
# Pairs classically read as antagonistic for Vashya (the hunter/prey style oppositions).
VASHYA_ANTAGONISTIC = {frozenset({"Vanachara", "Chatushpada"}), frozenset({"Jalachara", "Keeta"})}

# --- Yoni: animal per nakshatra ---
YONI_BY_NAKSHATRA = {
    "Ashwini": "Horse", "Bharani": "Elephant", "Krittika": "Sheep", "Rohini": "Serpent",
    "Mrigashira": "Serpent", "Ardra": "Dog", "Punarvasu": "Cat", "Pushya": "Sheep",
    "Ashlesha": "Cat", "Magha": "Rat", "Purva Phalguni": "Rat", "Uttara Phalguni": "Cow",
    "Hasta": "Buffalo", "Chitra": "Tiger", "Swati": "Buffalo", "Vishakha": "Tiger",
    "Anuradha": "Deer", "Jyeshtha": "Deer", "Mula": "Dog", "Purva Ashadha": "Monkey",
    "Uttara Ashadha": "Mongoose", "Shravana": "Monkey", "Dhanishtha": "Lion",
    "Shatabhisha": "Horse", "Purva Bhadrapada": "Lion", "Uttara Bhadrapada": "Cow",
    "Revati": "Elephant",
}
# The classical enemy pairs; the graded friendly/neutral distinctions are the part not
# reproduced here (see the module docstring).
YONI_ENEMIES = {
    frozenset({"Cow", "Tiger"}), frozenset({"Elephant", "Lion"}), frozenset({"Horse", "Buffalo"}),
    frozenset({"Dog", "Deer"}), frozenset({"Serpent", "Mongoose"}), frozenset({"Cat", "Rat"}),
    frozenset({"Monkey", "Sheep"}), frozenset({"Lion", "Elephant"}),
}

# --- Gana ---
GANA_BY_NAKSHATRA = {
    "Ashwini": "Deva", "Mrigashira": "Deva", "Punarvasu": "Deva", "Pushya": "Deva", "Hasta": "Deva",
    "Swati": "Deva", "Anuradha": "Deva", "Shravana": "Deva", "Revati": "Deva",
    "Bharani": "Manushya", "Rohini": "Manushya", "Ardra": "Manushya", "Purva Phalguni": "Manushya",
    "Uttara Phalguni": "Manushya", "Purva Ashadha": "Manushya", "Uttara Ashadha": "Manushya",
    "Purva Bhadrapada": "Manushya", "Uttara Bhadrapada": "Manushya",
    "Krittika": "Rakshasa", "Ashlesha": "Rakshasa", "Magha": "Rakshasa", "Chitra": "Rakshasa",
    "Vishakha": "Rakshasa", "Jyeshtha": "Rakshasa", "Mula": "Rakshasa", "Dhanishtha": "Rakshasa",
    "Shatabhisha": "Rakshasa",
}
GANA_POINTS = {
    ("Deva", "Deva"): 6, ("Manushya", "Manushya"): 6, ("Rakshasa", "Rakshasa"): 6,
    ("Deva", "Manushya"): 5, ("Manushya", "Deva"): 6,
    ("Deva", "Rakshasa"): 1, ("Rakshasa", "Deva"): 0,
    ("Manushya", "Rakshasa"): 0, ("Rakshasa", "Manushya"): 1,
}

# --- Nadi ---
NADI_BY_NAKSHATRA = {
    "Ashwini": "Adi", "Ardra": "Adi", "Punarvasu": "Adi", "Uttara Phalguni": "Adi", "Hasta": "Adi",
    "Jyeshtha": "Adi", "Mula": "Adi", "Shatabhisha": "Adi", "Purva Bhadrapada": "Adi",
    "Bharani": "Madhya", "Mrigashira": "Madhya", "Pushya": "Madhya", "Purva Phalguni": "Madhya",
    "Chitra": "Madhya", "Anuradha": "Madhya", "Purva Ashadha": "Madhya", "Dhanishtha": "Madhya",
    "Uttara Bhadrapada": "Madhya",
    "Krittika": "Antya", "Rohini": "Antya", "Ashlesha": "Antya", "Magha": "Antya", "Swati": "Antya",
    "Vishakha": "Antya", "Uttara Ashadha": "Antya", "Shravana": "Antya", "Revati": "Antya",
}

SOURCE = {"text": "Classical Ashtakoota guna milan tables", "chapter": None, "verse": None}


def _koota(name, points, detail_en, detail_hi, simplified=False):
    return {
        "koota": name, "points": points, "max_points": MAX_GUNAS[name],
        "detail_en": detail_en, "detail_hi": detail_hi,
        "simplified": simplified,
        "source": SOURCE, "source_status": "needs_review",
    }


def varna(bride_moon: float, groom_moon: float) -> dict:
    bride_v = VARNA_BY_SIGN[SIGNS[sign_index(bride_moon)]]
    groom_v = VARNA_BY_SIGN[SIGNS[sign_index(groom_moon)]]
    points = 1 if VARNA_RANK[groom_v] >= VARNA_RANK[bride_v] else 0
    return _koota("varna", points,
                  f"Bride's varna {bride_v}, groom's varna {groom_v}.",
                  f"वधू का वर्ण {bride_v}, वर का वर्ण {groom_v}।")


def vashya(bride_moon: float, groom_moon: float) -> dict:
    bride_g = VASHYA_BY_SIGN[SIGNS[sign_index(bride_moon)]]
    groom_g = VASHYA_BY_SIGN[SIGNS[sign_index(groom_moon)]]
    if bride_g == groom_g:
        points = 2.0
    elif frozenset({bride_g, groom_g}) in VASHYA_ANTAGONISTIC:
        points = 0.0
    else:
        points = 1.0
    return _koota("vashya", points,
                  f"Bride's vashya group {bride_g}, groom's {groom_g}.",
                  f"वधू का वश्य समूह {bride_g}, वर का {groom_g}।", simplified=True)


def _tara_count(from_nak: int, to_nak: int) -> int:
    return ((to_nak - from_nak) % 27) + 1


def tara(bride_moon: float, groom_moon: float) -> dict:
    bride_n = nakshatra_for(bride_moon)["index"]
    groom_n = nakshatra_for(groom_moon)["index"]
    # Each side counts to the other; a remainder of 0 (i.e. the 9th tara) or an even
    # remainder other than the inauspicious 3/5/7 positions is favourable.
    def half_point(a: int, b: int) -> float:
        remainder = _tara_count(a, b) % 9
        return 1.5 if remainder in (0, 2, 4, 6, 8) else 0.0

    points = half_point(bride_n, groom_n) + half_point(groom_n, bride_n)
    return _koota("tara", points,
                  f"Counting between {NAKSHATRAS[bride_n]} and {NAKSHATRAS[groom_n]} in both directions.",
                  f"{NAKSHATRAS[bride_n]} और {NAKSHATRAS[groom_n]} के बीच दोनों दिशाओं में गणना।")


def yoni(bride_moon: float, groom_moon: float) -> dict:
    bride_y = YONI_BY_NAKSHATRA[NAKSHATRAS[nakshatra_for(bride_moon)["index"]]]
    groom_y = YONI_BY_NAKSHATRA[NAKSHATRAS[nakshatra_for(groom_moon)["index"]]]
    if bride_y == groom_y:
        points = 4.0
    elif frozenset({bride_y, groom_y}) in YONI_ENEMIES:
        points = 0.0
    else:
        points = 2.0
    return _koota("yoni", points,
                  f"Bride's yoni {bride_y}, groom's yoni {groom_y}.",
                  f"वधू की योनि {bride_y}, वर की योनि {groom_y}।", simplified=True)


def graha_maitri(bride_moon: float, groom_moon: float) -> dict:
    bride_lord = SIGN_LORDS[sign_index(bride_moon)]
    groom_lord = SIGN_LORDS[sign_index(groom_moon)]
    if bride_lord == groom_lord:
        points = 5.0
    else:
        a = natural_relation(bride_lord, groom_lord)
        b = natural_relation(groom_lord, bride_lord)
        if a == "friend" and b == "friend":
            points = 5.0
        elif "friend" in (a, b) and "enemy" not in (a, b):
            points = 4.0
        elif a == "neutral" and b == "neutral":
            points = 3.0
        elif "enemy" in (a, b) and "friend" in (a, b):
            points = 1.0
        elif a == "enemy" and b == "enemy":
            points = 0.0
        else:
            points = 0.5
    return _koota("graha_maitri", points,
                  f"Moon-sign lords: bride {bride_lord}, groom {groom_lord}.",
                  f"चंद्र-राशि स्वामी: वधू {bride_lord}, वर {groom_lord}।")


def gana(bride_moon: float, groom_moon: float) -> dict:
    bride_g = GANA_BY_NAKSHATRA[NAKSHATRAS[nakshatra_for(bride_moon)["index"]]]
    groom_g = GANA_BY_NAKSHATRA[NAKSHATRAS[nakshatra_for(groom_moon)["index"]]]
    points = float(GANA_POINTS[(groom_g, bride_g)])
    return _koota("gana", points,
                  f"Bride's gana {bride_g}, groom's gana {groom_g}.",
                  f"वधू का गण {bride_g}, वर का गण {groom_g}।")


def bhakoot(bride_moon: float, groom_moon: float) -> dict:
    bride_s = sign_index(bride_moon)
    groom_s = sign_index(groom_moon)
    forward = ((groom_s - bride_s) % 12) + 1
    backward = ((bride_s - groom_s) % 12) + 1
    inauspicious = {frozenset({6, 8}), frozenset({9, 5}), frozenset({12, 2})}
    pair = frozenset({forward, backward})
    points = 0.0 if pair in inauspicious else 7.0
    return _koota("bhakoot", points,
                  f"Moon signs {SIGNS[bride_s]} and {SIGNS[groom_s]} stand {forward}/{backward} from each other.",
                  f"चंद्र राशियाँ {SIGNS[bride_s]} और {SIGNS[groom_s]} परस्पर {forward}/{backward} स्थान पर हैं।")


def nadi(bride_moon: float, groom_moon: float) -> dict:
    bride_n = NADI_BY_NAKSHATRA[NAKSHATRAS[nakshatra_for(bride_moon)["index"]]]
    groom_n = NADI_BY_NAKSHATRA[NAKSHATRAS[nakshatra_for(groom_moon)["index"]]]
    points = 0.0 if bride_n == groom_n else 8.0
    return _koota("nadi", points,
                  f"Bride's nadi {bride_n}, groom's nadi {groom_n}.",
                  f"वधू की नाड़ी {bride_n}, वर की नाड़ी {groom_n}।")


def _nadi_cancellations(bride_moon: float, groom_moon: float) -> list[dict]:
    """Classical Nadi dosha exceptions - checked only when Nadi actually scored zero."""
    bride_nak = nakshatra_for(bride_moon)
    groom_nak = nakshatra_for(groom_moon)
    bride_sign, groom_sign = sign_index(bride_moon), sign_index(groom_moon)
    cancellations = []
    if bride_nak["index"] == groom_nak["index"] and bride_nak["pada"] != groom_nak["pada"]:
        cancellations.append({
            "rule": "same_nakshatra_different_pada",
            "detail_en": "Both Moons share the same nakshatra but different padas, a classical Nadi dosha exception.",
            "detail_hi": "दोनों चंद्रमा एक ही नक्षत्र में परंतु भिन्न चरणों में हैं - यह नाड़ी दोष का एक शास्त्रीय अपवाद है।",
        })
    if bride_sign != groom_sign and bride_nak["index"] == groom_nak["index"]:
        cancellations.append({
            "rule": "same_nakshatra_different_rashi",
            "detail_en": "The shared nakshatra falls in different rashis for the two charts, a classical Nadi dosha exception.",
            "detail_hi": "साझा नक्षत्र दोनों कुंडलियों में भिन्न राशियों में पड़ता है - यह नाड़ी दोष का एक शास्त्रीय अपवाद है।",
        })
    return cancellations


def _bhakoot_cancellations(bride_moon: float, groom_moon: float) -> list[dict]:
    """Bhakoot dosha is classically waived when the two Moon-sign lords are the same
    planet or are natural friends."""
    bride_lord = SIGN_LORDS[sign_index(bride_moon)]
    groom_lord = SIGN_LORDS[sign_index(groom_moon)]
    cancellations = []
    if bride_lord == groom_lord:
        cancellations.append({
            "rule": "same_moon_sign_lord",
            "detail_en": f"Both Moon signs are ruled by {bride_lord}, a classical Bhakoot dosha exception.",
            "detail_hi": f"दोनों चंद्र राशियों के स्वामी {bride_lord} हैं - यह भकूट दोष का एक शास्त्रीय अपवाद है।",
        })
    elif natural_relation(bride_lord, groom_lord) == "friend" and natural_relation(groom_lord, bride_lord) == "friend":
        cancellations.append({
            "rule": "moon_sign_lords_are_friends",
            "detail_en": f"The Moon-sign lords ({bride_lord} and {groom_lord}) are natural friends, a classical Bhakoot dosha exception.",
            "detail_hi": f"चंद्र-राशि स्वामी ({bride_lord} और {groom_lord}) नैसर्गिक मित्र हैं - यह भकूट दोष का एक शास्त्रीय अपवाद है।",
        })
    return cancellations


def ashtakoota(bride_moon_longitude: float, groom_moon_longitude: float) -> dict:
    kootas = [
        varna(bride_moon_longitude, groom_moon_longitude),
        vashya(bride_moon_longitude, groom_moon_longitude),
        tara(bride_moon_longitude, groom_moon_longitude),
        yoni(bride_moon_longitude, groom_moon_longitude),
        graha_maitri(bride_moon_longitude, groom_moon_longitude),
        gana(bride_moon_longitude, groom_moon_longitude),
        bhakoot(bride_moon_longitude, groom_moon_longitude),
        nadi(bride_moon_longitude, groom_moon_longitude),
    ]
    by_name = {k["koota"]: k for k in kootas}
    total = sum(k["points"] for k in kootas)

    exceptions = []
    if by_name["nadi"]["points"] == 0:
        exceptions.extend(_nadi_cancellations(bride_moon_longitude, groom_moon_longitude))
    if by_name["bhakoot"]["points"] == 0:
        exceptions.extend(_bhakoot_cancellations(bride_moon_longitude, groom_moon_longitude))

    return {
        "kootas": kootas,
        "total_points": round(total, 1),
        "max_points": TOTAL_MAX,
        "exceptions_applied": exceptions,
        "simplified_kootas": [k["koota"] for k in kootas if k["simplified"]],
    }
