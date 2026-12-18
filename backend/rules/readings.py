"""Template-generated readings: planet-in-house (9x12), house-lord-in-house (12x12),
lagna-by-sign (12), and Moon-nakshatra (27). Built from small lookup tables rather than
291 hand-written strings, so no specific claim here is stronger than "general classical
signification" - every entry carries source_status "needs_review" per the product
principle of never inventing a verse citation.
"""
from __future__ import annotations

from .facts import build_facts

HOUSE_MEANING_EN = {
    1: "self, body, and overall vitality", 2: "accumulated wealth, family, and speech",
    3: "courage, effort, and siblings", 4: "home, mother, and emotional comfort",
    5: "intelligence, creativity, and children", 6: "daily work, health, and obstacles to work through",
    7: "partnerships and marriage", 8: "transformation, shared resources, and longevity",
    9: "fortune, father, and higher learning", 10: "career and public standing",
    11: "gains, income, and aspirations", 12: "rest, foreign connections, and spirituality",
}
HOUSE_MEANING_HI = {
    1: "स्वयं, शरीर और समग्र जीवन-शक्ति", 2: "संचित धन, परिवार और वाणी",
    3: "साहस, प्रयास और भाई-बहन", 4: "घर, माता और भावनात्मक सुख",
    5: "बुद्धि, रचनात्मकता और संतान", 6: "दैनिक कार्य, स्वास्थ्य और कार्य-बाधाएं",
    7: "साझेदारी और विवाह", 8: "रूपांतरण, साझा संसाधन और दीर्घायु",
    9: "भाग्य, पिता और उच्च शिक्षा", 10: "कर्म-क्षेत्र और सार्वजनिक प्रतिष्ठा",
    11: "लाभ, आय और आकांक्षाएं", 12: "विश्राम, विदेश-संबंध और आध्यात्मिकता",
}
HOUSE_LIFE_AREA = {
    1: "health", 2: "wealth", 3: None, 4: "family", 5: "children", 6: "health",
    7: "marriage", 8: None, 9: "spirituality", 10: "career", 11: "wealth", 12: "spirituality",
}
HOUSE_ORDINAL_EN = {1: "1st", 2: "2nd", 3: "3rd", 4: "4th", 5: "5th", 6: "6th", 7: "7th", 8: "8th", 9: "9th", 10: "10th", 11: "11th", 12: "12th"}
HOUSE_ORDINAL_HI = {1: "प्रथम", 2: "द्वितीय", 3: "तृतीय", 4: "चतुर्थ", 5: "पंचम", 6: "षष्ठ", 7: "सप्तम", 8: "अष्टम", 9: "नवम", 10: "दशम", 11: "एकादश", 12: "द्वादश"}

PLANET_NAME_HI = {
    "Sun": "सूर्य", "Moon": "चंद्रमा", "Mars": "मंगल", "Mercury": "बुध", "Jupiter": "गुरु",
    "Venus": "शुक्र", "Saturn": "शनि", "Rahu": "राहु", "Ketu": "केतु",
}
PLANET_KEYWORDS_EN = {
    "Sun": "authority, vitality, and self-confidence", "Moon": "mind, emotion, and adaptability",
    "Mars": "energy, courage, and initiative", "Mercury": "intellect, communication, and analysis",
    "Jupiter": "wisdom, growth, and optimism", "Venus": "relationship, comfort, and aesthetic sense",
    "Saturn": "discipline, patience, and sustained effort", "Rahu": "ambition and unconventional drive",
    "Ketu": "detachment and introspection",
}
PLANET_KEYWORDS_HI = {
    "Sun": "अधिकार, जीवन-शक्ति और आत्मविश्वास", "Moon": "मन, भावना और अनुकूलनशीलता",
    "Mars": "ऊर्जा, साहस और पहल", "Mercury": "बुद्धि, संवाद और विश्लेषण",
    "Jupiter": "ज्ञान, विस्तार और आशावाद", "Venus": "संबंध, सुख-सुविधा और सौंदर्यबोध",
    "Saturn": "अनुशासन, धैर्य और निरंतर प्रयास", "Rahu": "महत्वाकांक्षा और अपरंपरागत प्रेरणा",
    "Ketu": "वैराग्य और आत्मनिरीक्षण",
}

LAGNA_SIGN_TRAITS_EN = {
    "Aries": "Assertive, direct, and quick to initiate, with a pioneering, self-starting temperament.",
    "Taurus": "Steady, patient, and comfort-seeking, with a grounded, resource-building temperament.",
    "Gemini": "Curious, communicative, and adaptable, with a quick, information-gathering temperament.",
    "Cancer": "Nurturing, emotionally attuned, and protective, with a home- and family-oriented temperament.",
    "Leo": "Confident, dignified, and expressive, with a natural inclination to lead and be seen.",
    "Virgo": "Precise, analytical, and service-minded, with an improvement- and detail-oriented temperament.",
    "Libra": "Diplomatic, relationship-focused, and fairness-seeking, with a harmonising temperament.",
    "Scorpio": "Intense, investigative, and resilient, with a transformative, deeply focused temperament.",
    "Sagittarius": "Optimistic, philosophical, and freedom-loving, with an exploratory, meaning-seeking temperament.",
    "Capricorn": "Disciplined, ambitious, and patient, with a structured, long-term-building temperament.",
    "Aquarius": "Independent, idea-driven, and community-minded, with an unconventional, forward-looking temperament.",
    "Pisces": "Imaginative, compassionate, and intuitive, with a reflective, boundary-dissolving temperament.",
}
LAGNA_SIGN_TRAITS_HI = {
    "Aries": "दृढ़, प्रत्यक्ष और शीघ्र पहल करने वाला, अग्रणी एवं स्वतः-प्रेरित स्वभाव।",
    "Taurus": "स्थिर, धैर्यवान और सुख-चाहने वाला, संसाधन-निर्माण की प्रवृत्ति वाला स्वभाव।",
    "Gemini": "जिज्ञासु, संवादप्रिय और अनुकूलनशील, सूचना-संग्रहण की प्रवृत्ति वाला स्वभाव।",
    "Cancer": "पोषणकारी, भावनात्मक रूप से संवेदनशील और रक्षात्मक, घर-परिवार केंद्रित स्वभाव।",
    "Leo": "आत्मविश्वासी, गरिमापूर्ण और अभिव्यक्तिपूर्ण, नेतृत्व एवं दृश्यता की स्वाभाविक प्रवृत्ति।",
    "Virgo": "सटीक, विश्लेषणात्मक और सेवाभावी, सुधार एवं विवरण-केंद्रित स्वभाव।",
    "Libra": "कूटनीतिक, संबंध-केंद्रित और न्यायप्रिय, सामंजस्य बनाने वाला स्वभाव।",
    "Scorpio": "तीव्र, गवेषणात्मक और सहनशील, रूपांतरणकारी एवं गहन-केंद्रित स्वभाव।",
    "Sagittarius": "आशावादी, दार्शनिक और स्वतंत्रता-प्रिय, अन्वेषणात्मक एवं अर्थ-खोजी स्वभाव।",
    "Capricorn": "अनुशासित, महत्वाकांक्षी और धैर्यवान, संरचित एवं दीर्घकालिक-निर्माण स्वभाव।",
    "Aquarius": "स्वतंत्र, विचार-प्रेरित और सामुदायिक, अपरंपरागत एवं दूरदर्शी स्वभाव।",
    "Pisces": "कल्पनाशील, करुणामय और सहज-बोधी, चिंतनशील एवं सीमा-विलायक स्वभाव।",
}

NAKSHATRA_TRAITS_EN = {
    "Ashwini": "Symbol: horse's head; deity: the Ashwini Kumaras. Swift, pioneering, with a natural healing instinct.",
    "Bharani": "Symbol: yoni; deity: Yama. Intense, capable of bearing great responsibility, transformative.",
    "Krittika": "Symbol: razor/flame; deity: Agni. Sharp, purifying, incisive in judgement.",
    "Rohini": "Symbol: chariot/ox-cart; deity: Brahma. Nurturing, charming, growth-oriented.",
    "Mrigashira": "Symbol: deer's head; deity: Soma. Searching, gentle, endlessly curious.",
    "Ardra": "Symbol: teardrop; deity: Rudra. Capable of intense emotional transformation and sharp insight.",
    "Punarvasu": "Symbol: quiver of arrows; deity: Aditi. Renewing, optimistic, nurturing.",
    "Pushya": "Symbol: lotus/udder; deity: Brihaspati. Nourishing, protective, dutiful.",
    "Ashlesha": "Symbol: coiled serpent; deity: the Nagas. Penetrating, intuitive, can be guarded with others.",
    "Magha": "Symbol: throne; deity: the Pitris. Regal, tradition-honouring, carries ancestral pride.",
    "Purva Phalguni": "Symbol: hammock; deity: Bhaga. Pleasure-loving, creative, warm in relationships.",
    "Uttara Phalguni": "Symbol: bed legs; deity: Aryaman. Steady, helpful, principled in partnership.",
    "Hasta": "Symbol: hand; deity: Savitr. Skilful, resourceful, practical with the hands.",
    "Chitra": "Symbol: bright jewel; deity: Tvashtar/Vishvakarma. Artistic, visionary, likes to stand out.",
    "Swati": "Symbol: young shoot in the wind; deity: Vayu. Independent, adaptable, diplomatic.",
    "Vishakha": "Symbol: triumphal arch; deity: Indra-Agni. Determined, goal-focused, dual-natured drive.",
    "Anuradha": "Symbol: lotus; deity: Mitra. Devoted, friendship-oriented, disciplined.",
    "Jyeshtha": "Symbol: earring/umbrella; deity: Indra. Protective, authoritative, carries responsibility well.",
    "Mula": "Symbol: bundle of roots; deity: Nirriti. Root-seeking, investigative, transformative.",
    "Purva Ashadha": "Symbol: fan/tusk; deity: Apah. Invincible drive, persuasive, takes an early advantage.",
    "Uttara Ashadha": "Symbol: elephant tusk; deity: the Vishvadevas. Enduring, principled, builds for the long term.",
    "Shravana": "Symbol: ear/footprints; deity: Vishnu. An attentive listener, learning-oriented, connecting.",
    "Dhanishtha": "Symbol: drum; deity: the Vasus. Rhythmic, ambitious, drawn to music and wealth.",
    "Shatabhisha": "Symbol: empty circle; deity: Varuna. Healing-oriented, drawn to research, independent.",
    "Purva Bhadrapada": "Symbol: funeral cot/sword; deity: Aja Ekapada. Intense idealism and transformative drive.",
    "Uttara Bhadrapada": "Symbol: twin/serpent; deity: Ahir Budhnya. Deep wisdom, quiet strength, steady depth.",
    "Revati": "Symbol: fish/drum; deity: Pushan. Nurturing completion, a gentle guide to others, journey's end.",
}
NAKSHATRA_TRAITS_HI = {
    "Ashwini": "प्रतीक: अश्व-शीर्ष; देवता: अश्विनी कुमार। द्रुत, अग्रणी, स्वाभाविक उपचार-प्रवृत्ति।",
    "Bharani": "प्रतीक: योनि; देवता: यम। तीव्र, बड़ी जिम्मेदारी वहन करने में सक्षम, रूपांतरणकारी।",
    "Krittika": "प्रतीक: छुरा/अग्नि; देवता: अग्नि। तीक्ष्ण, शुद्धिकारी, निर्णय में पैना।",
    "Rohini": "प्रतीक: रथ/बैलगाड़ी; देवता: ब्रह्मा। पोषणकारी, आकर्षक, विकासोन्मुख।",
    "Mrigashira": "प्रतीक: हिरण-शीर्ष; देवता: सोम। खोजी, सौम्य, अत्यंत जिज्ञासु।",
    "Ardra": "प्रतीक: अश्रु-बिंदु; देवता: रुद्र। गहन भावनात्मक रूपांतरण और तीक्ष्ण अंतर्दृष्टि में सक्षम।",
    "Punarvasu": "प्रतीक: तरकश; देवता: अदिति। नवीनीकरणकारी, आशावादी, पोषणकारी।",
    "Pushya": "प्रतीक: कमल/थन; देवता: बृहस्पति। पोषक, रक्षात्मक, कर्तव्यनिष्ठ।",
    "Ashlesha": "प्रतीक: कुंडलित सर्प; देवता: नाग। गहन, सहज-बोधी, दूसरों के प्रति सतर्क।",
    "Magha": "प्रतीक: सिंहासन; देवता: पितर। राजसी, परंपरा-सम्मानी, पूर्वज-गर्व वाला।",
    "Purva Phalguni": "प्रतीक: झूला; देवता: भग। सुख-प्रिय, रचनात्मक, संबंधों में उष्ण।",
    "Uttara Phalguni": "प्रतीक: पलंग के पाये; देवता: अर्यमा। स्थिर, सहायक, साझेदारी में सिद्धांतनिष्ठ।",
    "Hasta": "प्रतीक: हाथ; देवता: सवितृ। कुशल, साधन-संपन्न, व्यावहारिक।",
    "Chitra": "प्रतीक: चमकीला रत्न; देवता: त्वष्टा/विश्वकर्मा। कलात्मक, दूरदर्शी, विशिष्ट दिखना पसंद।",
    "Swati": "प्रतीक: वायु में युवा अंकुर; देवता: वायु। स्वतंत्र, अनुकूलनशील, कूटनीतिक।",
    "Vishakha": "प्रतीक: विजय-द्वार; देवता: इंद्र-अग्नि। दृढ़निश्चयी, लक्ष्य-केंद्रित, द्वैध प्रेरणा।",
    "Anuradha": "प्रतीक: कमल; देवता: मित्र। समर्पित, मित्रता-उन्मुख, अनुशासित।",
    "Jyeshtha": "प्रतीक: बाली/छाता; देवता: इंद्र। रक्षात्मक, अधिकारपूर्ण, उत्तरदायित्व निभाने वाला।",
    "Mula": "प्रतीक: जड़ों का बंडल; देवता: निऋति। मूल-खोजी, गवेषणात्मक, रूपांतरणकारी।",
    "Purva Ashadha": "प्रतीक: पंखा/दांत; देवता: आपः। अजेय प्रेरणा, प्रेरक, प्रारंभिक लाभ लेने वाला।",
    "Uttara Ashadha": "प्रतीक: हाथी-दांत; देवता: विश्वेदेवा। धैर्यवान, सिद्धांतनिष्ठ, दीर्घकालिक निर्माण करने वाला।",
    "Shravana": "प्रतीक: कान/पदचिह्न; देवता: विष्णु। ध्यानपूर्वक सुनने वाला, शिक्षा-उन्मुख, जोड़ने वाला।",
    "Dhanishtha": "प्रतीक: ढोल; देवता: वसु। लयबद्ध, महत्वाकांक्षी, संगीत और धन की ओर आकर्षित।",
    "Shatabhisha": "प्रतीक: खाली वृत्त; देवता: वरुण। उपचार-उन्मुख, शोध की ओर आकर्षित, स्वतंत्र।",
    "Purva Bhadrapada": "प्रतीक: अर्थी/तलवार; देवता: अज एकपाद। गहन आदर्शवाद और रूपांतरणकारी प्रेरणा।",
    "Uttara Bhadrapada": "प्रतीक: युगल/सर्प; देवता: अहिर्बुध्न्य। गहन ज्ञान, शांत शक्ति, स्थिर गहराई।",
    "Revati": "प्रतीक: मछली/ढोल; देवता: पूषन। पोषणकारी पूर्णता, दूसरों की सौम्य मार्गदर्शक, यात्रा का समापन।",
}


def _reading(reading_id: str, category: str, text_en: str, text_hi: str, life_area: str | None, tags: list[str]) -> dict:
    return {
        "id": reading_id, "category": category, "result_en": text_en, "result_hi": text_hi,
        "source": {"text": "General classical signification (Parashari tradition)", "chapter": None, "verse": None},
        "source_status": "needs_review", "confidence": "low",
        "life_areas": [life_area] if life_area else [],
        "tags": tags,
    }


def planet_in_house_readings(chart: dict) -> list[dict]:
    facts = build_facts(chart)
    readings = []
    for name, data in facts["planets"].items():
        house = data["house"]
        text_en = (
            f"{name} is placed in the {HOUSE_ORDINAL_EN[house]} house ({HOUSE_MEANING_EN[house]}), "
            f"bringing its themes of {PLANET_KEYWORDS_EN[name]} into this area of life."
        )
        text_hi = (
            f"{PLANET_NAME_HI[name]}, {HOUSE_ORDINAL_HI[house]} भाव ({HOUSE_MEANING_HI[house]}) में स्थित है, "
            f"जो इस क्षेत्र में {PLANET_KEYWORDS_HI[name]} के विषय लाता है।"
        )
        readings.append(_reading(f"planet_in_house.{name}.{house}", "planet_in_house", text_en, text_hi, HOUSE_LIFE_AREA[house], tags=[name, f"house_{house}"]))
    return readings


def house_lord_in_house_readings(chart: dict) -> list[dict]:
    facts = build_facts(chart)
    readings = []
    for house in range(1, 13):
        lord = facts["house_lord"][house]
        in_house = facts["planets"][lord]["house"]
        text_en = (
            f"The lord of the {HOUSE_ORDINAL_EN[house]} house ({HOUSE_MEANING_EN[house]}) is {lord}, "
            f"placed in the {HOUSE_ORDINAL_EN[in_house]} house ({HOUSE_MEANING_EN[in_house]}), "
            f"linking these two areas of life."
        )
        text_hi = (
            f"{HOUSE_ORDINAL_HI[house]} भाव ({HOUSE_MEANING_HI[house]}) का स्वामी {PLANET_NAME_HI[lord]} है, "
            f"जो {HOUSE_ORDINAL_HI[in_house]} भाव ({HOUSE_MEANING_HI[in_house]}) में स्थित है, "
            f"जो इन दोनों क्षेत्रों को आपस में जोड़ता है।"
        )
        readings.append(_reading(f"lord_in_house.{house}.{in_house}", "lord_in_house", text_en, text_hi, HOUSE_LIFE_AREA[house], tags=[lord, f"house_{house}"]))
    return readings


def lagna_sign_reading(chart: dict) -> dict:
    sign = chart["lagna"]["sign"]
    return _reading(
        f"lagna_sign.{sign}", "lagna_sign",
        f"{sign} Lagna: {LAGNA_SIGN_TRAITS_EN[sign]}",
        f"{sign} लग्न: {LAGNA_SIGN_TRAITS_HI[sign]}",
        None, tags=[sign],
    )


def moon_nakshatra_reading(chart: dict) -> dict:
    nakshatra = chart["panchang"]["nakshatra"]
    return _reading(
        f"moon_nakshatra.{nakshatra}", "moon_nakshatra",
        f"Moon in {nakshatra}: {NAKSHATRA_TRAITS_EN[nakshatra]}",
        f"चंद्रमा {nakshatra} नक्षत्र में: {NAKSHATRA_TRAITS_HI[nakshatra]}",
        None, tags=[nakshatra],
    )


def all_readings(chart: dict) -> dict:
    return {
        "planet_in_house": planet_in_house_readings(chart),
        "lord_in_house": house_lord_in_house_readings(chart),
        "lagna_sign": lagna_sign_reading(chart),
        "moon_nakshatra": moon_nakshatra_reading(chart),
    }
