"""A plain-language opening summary of a chart.

Everything else in this project is written for someone who already knows what a lagna
or a dasha is. This is the one piece written for someone who does not: ordinary
sentences first, with the Sanskrit term in brackets afterwards so the vocabulary is
still there to learn rather than assumed.

It also heads off the single most common confusion there is. "Rashi" in Indian
astrology means the **Moon's** sign in the **sidereal** zodiac. The "star sign" people
know from newspapers is the **Sun's** sign in the **tropical** zodiac. For most people
those are two different signs, and without being told why, the chart simply looks
wrong - which is exactly how this summary came to be written.
"""
from __future__ import annotations

from datetime import datetime, timezone

import swisseph as swe

from backend.engine.core import SIGNS, julian_day_utc, norm360
from .readings import LAGNA_SIGN_TRAITS_EN, LAGNA_SIGN_TRAITS_HI

SIGN_HI = {
    "Aries": "मेष", "Taurus": "वृषभ", "Gemini": "मिथुन", "Cancer": "कर्क",
    "Leo": "सिंह", "Virgo": "कन्या", "Libra": "तुला", "Scorpio": "वृश्चिक",
    "Sagittarius": "धनु", "Capricorn": "मकर", "Aquarius": "कुंभ", "Pisces": "मीन",
}

PLANET_HI = {
    "Sun": "सूर्य", "Moon": "चंद्र", "Mars": "मंगल", "Mercury": "बुध",
    "Jupiter": "गुरु", "Venus": "शुक्र", "Saturn": "शनि", "Rahu": "राहु", "Ketu": "केतु",
}

NAKSHATRA_HI = {
    "Ashwini": "अश्विनी", "Bharani": "भरणी", "Krittika": "कृत्तिका", "Rohini": "रोहिणी",
    "Mrigashira": "मृगशिरा", "Ardra": "आर्द्रा", "Punarvasu": "पुनर्वसु", "Pushya": "पुष्य",
    "Ashlesha": "आश्लेषा", "Magha": "मघा", "Purva Phalguni": "पूर्वा फाल्गुनी",
    "Uttara Phalguni": "उत्तरा फाल्गुनी", "Hasta": "हस्त", "Chitra": "चित्रा",
    "Swati": "स्वाति", "Vishakha": "विशाखा", "Anuradha": "अनुराधा", "Jyeshtha": "ज्येष्ठा",
    "Mula": "मूल", "Purva Ashadha": "पूर्वाषाढ़ा", "Uttara Ashadha": "उत्तराषाढ़ा",
    "Shravana": "श्रवण", "Dhanishtha": "धनिष्ठा", "Shatabhisha": "शतभिषा",
    "Purva Bhadrapada": "पूर्वा भाद्रपदा", "Uttara Bhadrapada": "उत्तरा भाद्रपदा",
    "Revati": "रेवती",
}

AREA_EN = {
    "career": "work and career", "wealth": "money", "marriage": "marriage and partnership",
    "health": "health", "children": "children", "education": "study and learning",
    "family": "family life", "spirituality": "inner life",
}

AREA_HI = {
    "career": "कार्य और करियर", "wealth": "धन", "marriage": "विवाह और साझेदारी",
    "health": "स्वास्थ्य", "children": "संतान", "education": "शिक्षा",
    "family": "पारिवारिक जीवन", "spirituality": "आध्यात्मिक जीवन",
}


def tropical_sun_sign(chart: dict) -> str:
    """The 'star sign' a newspaper would give: the Sun, in the tropical zodiac.

    The engine works sidereally throughout, so this adds the ayanamsa back on - it
    exists only to explain the difference to the reader, never to interpret from.
    """
    birth_utc = datetime.fromisoformat(chart["birth"]["datetime_utc"])
    jd = julian_day_utc(birth_utc)
    sun_sidereal = next(p["longitude"] for p in chart["planets"] if p["name"] == "Sun")
    return SIGNS[int(norm360(sun_sidereal + swe.get_ayanamsa_ut(jd)) // 30)]


def current_mahadasha(chart: dict, now: datetime | None = None) -> dict:
    """The mahadasha running *now*, not the one running at birth.

    `mahadashas[0]` is the period the person was born into, which for anyone over a few
    years old is long finished - the Overview card labelled "Current Dasha" was showing
    a period that had ended 22 years earlier. Falls back to the last period for a chart
    whose sequence has run out, and to the first for a future birth date.
    """
    moment = now or datetime.now(timezone.utc)
    periods = chart["dasha"]["mahadashas"]
    for period in periods:
        start = datetime.fromisoformat(period["start"])
        end = datetime.fromisoformat(period["end"])
        if start <= moment < end:
            return period
    return periods[0] if moment < datetime.fromisoformat(periods[0]["start"]) else periods[-1]


def _strongest_area(chart: dict) -> tuple[str, float] | None:
    areas = chart.get("life_areas") or {}
    if not areas:
        return None
    best = max(areas.values(), key=lambda a: a.get("strength_score", 0))
    return best["area"], best.get("strength_score", 0)


def plain_summary(chart: dict) -> dict:
    """Four short paragraphs, in both languages, that assume no prior knowledge."""
    lagna_sign = chart["lagna"]["sign"]
    moon = next(p for p in chart["planets"] if p["name"] == "Moon")
    nakshatra = chart["panchang"]["nakshatra"]
    maha = current_mahadasha(chart)
    maha_until = maha["end"][:10]
    sun_tropical = tropical_sun_sign(chart)
    moon_sign = moon["sign"]

    lagna_trait_en = LAGNA_SIGN_TRAITS_EN[lagna_sign].rstrip(".")
    lagna_trait_hi = LAGNA_SIGN_TRAITS_HI[lagna_sign].rstrip("।")

    en = [
        f"At the moment you were born, {lagna_sign} was rising on the eastern horizon. "
        f"That is your rising sign (lagna), and it is the frame the whole chart is built on - "
        f"traditionally read as {lagna_trait_en}.",

        f"The Moon was in {moon_sign}. In Indian astrology this is what people mean by "
        f"\"your sign\" (rashi), and it is taken to describe the mind and emotions rather "
        f"than outward personality. The Moon was in the lunar mansion {nakshatra} "
        f"(nakshatra), which is what the timing of your life periods is calculated from.",

        f"Right now you are in a {maha['lord']} period (mahadasha), running until {maha_until}. "
        f"Indian astrology divides life into long planetary periods like this one, and the "
        f"forecasts in this app are mostly about where you are in that cycle.",
    ]

    hi = [
        f"आपके जन्म के समय पूर्व क्षितिज पर {SIGN_HI[lagna_sign]} राशि उदय हो रही थी। "
        f"यही आपका लग्न है, और पूरी कुंडली इसी आधार पर बनती है - "
        f"परंपरागत रूप से इसे {lagna_trait_hi} माना जाता है।",

        f"चंद्रमा {SIGN_HI[moon_sign]} राशि में था। भारतीय ज्योतिष में \"आपकी राशि\" से यही "
        f"अभिप्राय होता है, और इसे बाहरी व्यक्तित्व के बजाय मन और भावनाओं का सूचक माना जाता है। "
        f"चंद्रमा {NAKSHATRA_HI.get(nakshatra, nakshatra)} नक्षत्र में था, "
        f"जिससे आपकी दशाओं की गणना होती है।",

        f"इस समय आप {PLANET_HI[maha['lord']]} की महादशा में हैं, जो {maha_until} तक चलेगी। "
        f"भारतीय ज्योतिष जीवन को इसी प्रकार की लंबी ग्रह-अवधियों में बाँटता है, और इस ऐप के "
        f"पूर्वानुमान मुख्यतः इसी चक्र में आपकी स्थिति पर आधारित हैं।",
    ]

    strongest = _strongest_area(chart)
    if strongest and strongest[1] > 0:
        area, _score = strongest
        en.append(
            f"Of the eight areas of life this app looks at, your chart is read as most "
            f"supportive around {AREA_EN.get(area, area)}. The Life Areas page shows why, "
            f"fact by fact."
        )
        hi.append(
            f"इस ऐप द्वारा देखे जाने वाले आठ जीवन-क्षेत्रों में, आपकी कुंडली "
            f"{AREA_HI.get(area, area)} के लिए सर्वाधिक अनुकूल मानी जाती है। "
            f"\"जीवन-क्षेत्र\" पृष्ठ पर इसका कारण तथ्यवार दिया गया है।"
        )

    result = {
        "paragraphs_en": en,
        "paragraphs_hi": hi,
        "lagna_sign": lagna_sign,
        "moon_sign": moon_sign,
        "nakshatra": nakshatra,
        "mahadasha_lord": maha["lord"],
        "mahadasha_until": maha_until,
        "tropical_sun_sign": sun_tropical,
    }

    # Only worth explaining when the two actually differ, which is most of the time.
    if sun_tropical != moon_sign:
        result["star_sign_note_en"] = (
            f"If you have been told your sign is {sun_tropical}, that is your \"star sign\" "
            f"from the Western zodiac, which uses the Sun. Indian astrology uses the Moon "
            f"and a different starting point for the zodiac, so the two usually differ. "
            f"Neither is a mistake - they are answering different questions."
        )
        result["star_sign_note_hi"] = (
            f"यदि आपको बताया गया है कि आपकी राशि {SIGN_HI[sun_tropical]} है, तो वह पाश्चात्य "
            f"ज्योतिष की \"सन साइन\" है, जो सूर्य पर आधारित है। भारतीय ज्योतिष चंद्रमा को और "
            f"राशिचक्र के भिन्न प्रारंभ-बिंदु को आधार बनाता है, इसलिए दोनों प्रायः अलग होती हैं। "
            f"इनमें कोई त्रुटि नहीं है - दोनों अलग प्रश्नों का उत्तर देती हैं।"
        )
    return result
