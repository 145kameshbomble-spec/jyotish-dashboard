"""Kundli Milan: Ashtakoota points, Manglik comparison (after cancellations), and a
chart-level comparison that goes beyond the guna count.

Tone follows docs/PRINCIPLES.md: this module describes where two charts support each
other and what the pair may want to give attention to. It never tells anyone whether to
marry, and it never frames a low score as a verdict.
"""
from __future__ import annotations

from backend.engine.core import SIGNS, sign_index
from backend.rules.engine import evaluate_doshas
from backend.rules.facts import build_facts, relative_shadbala_rank

from .ashtakoota import ashtakoota

MARRIAGE_KARAKAS = ("Venus", "Jupiter")


def _moon_longitude(chart: dict) -> float:
    return next(p["longitude"] for p in chart["planets"] if p["name"] == "Moon")


def _manglik_status(chart: dict) -> dict:
    for dosha in evaluate_doshas(chart):
        if dosha["id"] == "manglik_dosha":
            return {
                "status": dosha["status"],
                "result_en": dosha["result_en"],
                "result_hi": dosha["result_hi"],
                "source": dosha["source"],
                "source_status": dosha["source_status"],
            }
    return {"status": "absent", "result_en": None, "result_hi": None, "source": None, "source_status": "needs_review"}


def manglik_comparison(bride: dict, groom: dict) -> dict:
    bride_m = _manglik_status(bride)
    groom_m = _manglik_status(groom)
    bride_active = bride_m["status"] == "present"
    groom_active = groom_m["status"] == "present"

    if bride_active and groom_active:
        summary_en = "Both charts show a Manglik placement that survives its classical cancellations. Classically, when both partners share it, the factor is considered to balance out between them."
        summary_hi = "दोनों कुंडलियों में मांगलिक स्थिति है जो अपने शास्त्रीय निवारणों के बाद भी बनी रहती है। परंपरागत रूप से जब दोनों साथियों में यह समान रूप से हो, तो इसे परस्पर संतुलित माना जाता है।"
    elif bride_active or groom_active:
        summary_en = "One chart shows a Manglik placement that survives its classical cancellations and the other does not. Traditionally this is read as something to be aware of in timing and expectations, not as a barrier."
        summary_hi = "एक कुंडली में मांगलिक स्थिति शास्त्रीय निवारणों के बाद भी बनी रहती है और दूसरी में नहीं। परंपरागत रूप से इसे समय और अपेक्षाओं के संदर्भ में ध्यान रखने योग्य माना जाता है, बाधा के रूप में नहीं।"
    else:
        summary_en = "Neither chart carries an active Manglik placement once the classical cancellations are applied."
        summary_hi = "शास्त्रीय निवारण लागू करने के बाद किसी भी कुंडली में सक्रिय मांगलिक स्थिति नहीं है।"

    return {"bride": bride_m, "groom": groom_m, "both_manglik": bride_active and groom_active,
            "summary_en": summary_en, "summary_hi": summary_hi}


def _seventh_house_picture(chart: dict) -> dict:
    facts = build_facts(chart)
    seventh_sign = facts["house_sign"][7]
    seventh_lord = facts["house_lord"][7]
    occupants = [name for name, data in facts["planets"].items() if data["house"] == 7]
    aspecting = sorted(facts["aspects_on_house"][7])
    return {
        "sign": seventh_sign,
        "lord": seventh_lord,
        "lord_house": facts["planets"][seventh_lord]["house"],
        "lord_strength": relative_shadbala_rank(chart, seventh_lord),
        "occupants": occupants,
        "aspecting": aspecting,
    }


def _karaka_picture(chart: dict) -> dict:
    return {
        karaka: {
            "house": next(p["house"] for p in chart["planets"] if p["name"] == karaka),
            "dignity": next(p["dignity"] for p in chart["planets"] if p["name"] == karaka),
            "strength": relative_shadbala_rank(chart, karaka),
            "afflictions": chart["planet_status"].get(karaka, {}).get("afflictions", []),
        }
        for karaka in MARRIAGE_KARAKAS
    }


def _current_dasha(chart: dict) -> dict:
    maha = chart["dasha"]["mahadashas"][0]
    return {"mahadasha_lord": maha["lord"], "antardasha_lord": maha["antardashas"][0]["lord"]}


def beyond_gunas(bride: dict, groom: dict) -> dict:
    """The guna count is only a summary; classical practice also compares the 7th house,
    its lord, the marriage karakas, the D9 of both charts, and the running dashas."""
    supporting_en, supporting_hi, attention_en, attention_hi = [], [], [], []

    bride_7, groom_7 = _seventh_house_picture(bride), _seventh_house_picture(groom)
    for label, picture in (("Bride", bride_7), ("Groom", groom_7)):
        if picture["lord_strength"] == "strong":
            supporting_en.append(f"{label}'s 7th lord ({picture['lord']}) ranks strong in this chart's Shadbala.")
            supporting_hi.append(f"{'वधू' if label == 'Bride' else 'वर'} का सप्तमेश ({picture['lord']}) इस कुंडली के षड्बल में बलवान है।")
        elif picture["lord_strength"] == "weak":
            attention_en.append(f"{label}'s 7th lord ({picture['lord']}) ranks relatively weak, so partnership matters may need more conscious effort.")
            attention_hi.append(f"{'वधू' if label == 'Bride' else 'वर'} का सप्तमेश ({picture['lord']}) तुलनात्मक रूप से निर्बल है, अतः साझेदारी के विषयों में अधिक सचेत प्रयास उपयोगी रहेगा।")

    bride_k, groom_k = _karaka_picture(bride), _karaka_picture(groom)
    for label, karakas in (("Bride", bride_k), ("Groom", groom_k)):
        for karaka, picture in karakas.items():
            if picture["afflictions"]:
                attention_en.append(f"{label}'s {karaka} carries {', '.join(picture['afflictions'])}, worth keeping in mind for expectations around {('comfort and affection' if karaka == 'Venus' else 'shared values and guidance')}.")
                attention_hi.append(f"{'वधू' if label == 'Bride' else 'वर'} के {karaka} पर {', '.join(picture['afflictions'])} है, जिसे {'सुख और स्नेह' if karaka == 'Venus' else 'साझा मूल्यों और मार्गदर्शन'} से जुड़ी अपेक्षाओं के संदर्भ में ध्यान में रखना उपयोगी है।")
            elif picture["strength"] == "strong":
                supporting_en.append(f"{label}'s {karaka} is relatively strong, supporting {('warmth and ease' if karaka == 'Venus' else 'shared perspective')} in partnership.")
                supporting_hi.append(f"{'वधू' if label == 'Bride' else 'वर'} का {karaka} तुलनात्मक रूप से बलवान है, जो साझेदारी में {'स्नेह और सहजता' if karaka == 'Venus' else 'साझा दृष्टिकोण'} को सहयोग देता है।")

    bride_d9 = bride["divisional_charts"]["D9"]["lagna"]
    groom_d9 = groom["divisional_charts"]["D9"]["lagna"]
    if bride_d9 == groom_d9:
        supporting_en.append(f"Both D9 (Navamsha) charts rise in the same sign ({bride_d9}), classically read as a shared underlying temperament in marriage.")
        supporting_hi.append(f"दोनों की D9 (नवांश) कुंडली एक ही राशि ({bride_d9}) में उदित होती है, जिसे परंपरागत रूप से विवाह में साझा अंतर्निहित प्रकृति के रूप में देखा जाता है।")

    bride_dasha, groom_dasha = _current_dasha(bride), _current_dasha(groom)

    return {
        "seventh_house": {"bride": bride_7, "groom": groom_7},
        "marriage_karakas": {"bride": bride_k, "groom": groom_k},
        "navamsha_lagna": {"bride": bride_d9, "groom": groom_d9},
        "current_dasha": {"bride": bride_dasha, "groom": groom_dasha},
        "supporting_factors_en": supporting_en,
        "supporting_factors_hi": supporting_hi,
        "areas_to_work_on_en": attention_en,
        "areas_to_work_on_hi": attention_hi,
    }


def _overall_wording(points: float, max_points: int) -> tuple[str, str]:
    share = points / max_points
    if share >= 0.75:
        return (
            f"The Ashtakoota count comes to {points:g} of {max_points}, a broadly supportive match on the traditional measure. The chart-level comparison below matters just as much as the number.",
            f"अष्टकूट गणना {max_points} में से {points:g} है, जो पारंपरिक माप पर व्यापक रूप से अनुकूल मेल है। नीचे दी गई कुंडली-स्तरीय तुलना इस संख्या जितनी ही महत्वपूर्ण है।",
        )
    if share >= 0.5:
        return (
            f"The Ashtakoota count comes to {points:g} of {max_points}, a moderate match on the traditional measure. Traditional practice reads this alongside the chart-level comparison below rather than on its own.",
            f"अष्टकूट गणना {max_points} में से {points:g} है, जो पारंपरिक माप पर मध्यम मेल है। परंपरागत पद्धति इसे अकेले नहीं, बल्कि नीचे दी गई कुंडली-स्तरीय तुलना के साथ पढ़ती है।",
        )
    return (
        f"The Ashtakoota count comes to {points:g} of {max_points}. A lower count points to areas the pair may want to give conscious attention to - it is one traditional measure among several, and the chart-level comparison below carries real weight too.",
        f"अष्टकूट गणना {max_points} में से {points:g} है। कम गणना उन क्षेत्रों की ओर संकेत करती है जिन पर दोनों सचेत ध्यान देना चाहें - यह कई पारंपरिक मापों में से एक है, और नीचे दी गई कुंडली-स्तरीय तुलना का भी वास्तविक महत्व है।",
    )


def milan(bride: dict, groom: dict) -> dict:
    gunas = ashtakoota(_moon_longitude(bride), _moon_longitude(groom))
    summary_en, summary_hi = _overall_wording(gunas["total_points"], gunas["max_points"])
    return {
        "ashtakoota": gunas,
        "manglik": manglik_comparison(bride, groom),
        "beyond_gunas": beyond_gunas(bride, groom),
        "summary_en": summary_en,
        "summary_hi": summary_hi,
        "disclaimer_en": "This is a traditional compatibility reading, not advice for or against a relationship. Decisions about marriage belong to the people involved.",
        "disclaimer_hi": "यह एक पारंपरिक अनुकूलता विश्लेषण है, किसी संबंध के पक्ष या विपक्ष में सलाह नहीं। विवाह से जुड़े निर्णय संबंधित व्यक्तियों के अपने हैं।",
    }
