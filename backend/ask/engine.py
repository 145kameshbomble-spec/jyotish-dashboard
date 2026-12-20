"""Answers questions strictly from the fact index built out of this chart.

Design constraint, taken from the roadmap and docs/PRINCIPLES.md: the reply may only
contain text that some rule, reading, remedy or forecast already produced, plus fixed
framing sentences defined here. There is no free-text generation, so the engine cannot
invent an astrological claim - at worst it retrieves the wrong fact, and the citations
make that visible. When nothing clears the relevance bar it says so instead of guessing.

Refusals are deliberate, not accidental: longevity/death questions, medical/legal/money
decisions and "should I buy this gemstone" are all routed to fixed, calm responses that
honour the principles rather than being answered from the chart.
"""
from __future__ import annotations

import re

from backend.rules.banned_words import find_banned_words

from .index import AREA_TAGS, PLANET_TAGS, TOPIC_TAGS, build_fact_index

MIN_RELEVANCE = 2.0
MAX_FACTS = 4

# Questions that must never be answered from the chart, whatever the data says.
# Hindi is matched with its own patterns rather than bolted onto the English ones:
# the sentence shape is different ("क्या मुझे ... चाहिए?" has no "should I"), so a
# single pattern silently missed every Devanagari phrasing.
LONGEVITY_PATTERNS = re.compile(
    r"(\b(when (will|do) (i|he|she|they) (die|pass away)|how long will i live|"
    r"time of (my )?death|lifespan|longevity|will i die)\b"
    r"|कब मरूंगा|मृत्यु कब|कब होगी|आयु कितनी|कितने साल जी)", re.IGNORECASE)

MEDICAL_DECISION = re.compile(
    r"(\b(should i (take|stop|start|continue) (the |my |this )?(medicine|medication|treatment|surgery|operation)"
    r"|do i have (cancer|diabetes|a disease|an illness)|diagnose|diagnosis)\b"
    r"|दवा|इलाज|ऑपरेशन|सर्जरी)", re.IGNORECASE)

LEGAL_FINANCIAL_DECISION = re.compile(
    r"(\b(should i (invest|buy|sell|put money)( in)?\b.{0,20}\b(stocks?|shares?|crypto|bitcoin|property|land|gold|fund)"
    r"|should i buy (a )?(property|house|flat|land)"
    r"|will i win (the )?(case|lawsuit|court)|court case|lawsuit)\b"
    r"|मुकदमा|निवेश|शेयर में)", re.IGNORECASE)

_GEM_EN = r"gemstone|gem stone|ruby|pearl|coral|emerald|sapphire|diamond|gomed|hessonite|cat'?s eye"
_GEM_HI = r"रत्न|नीलम|पुखराज|माणिक|मोती|मूंगा|पन्ना|गोमेद|लहसुनिया|हीरा"
GEMSTONE_PURCHASE = re.compile(
    rf"(\b(should i (buy|wear)|which|what)\b.{{0,25}}\b({_GEM_EN})\b"
    rf"|\b({_GEM_EN})\b.{{0,25}}\b(buy|wear|should)\b"
    rf"|({_GEM_HI}).{{0,25}}(पहन|खरीद|धारण)"
    rf"|(पहन|खरीद|धारण).{{0,25}}({_GEM_HI}))", re.IGNORECASE)

PROFESSIONAL_TOPICS = {
    "health": (
        "This is a traditional reading, not medical advice. Please consult a qualified doctor for anything concerning your health.",
        "यह एक पारंपरिक विश्लेषण है, चिकित्सीय सलाह नहीं। स्वास्थ्य से जुड़े किसी भी विषय के लिए कृपया किसी योग्य चिकित्सक से परामर्श करें।",
    ),
    "wealth": (
        "This is a traditional reading, not financial advice. Please consult a qualified financial professional for money decisions.",
        "यह एक पारंपरिक विश्लेषण है, वित्तीय सलाह नहीं। धन संबंधी निर्णयों के लिए कृपया किसी योग्य वित्तीय विशेषज्ञ से परामर्श करें।",
    ),
    "legal": (
        "This is a traditional reading, not legal advice. Please consult a qualified lawyer about legal matters.",
        "यह एक पारंपरिक विश्लेषण है, कानूनी सलाह नहीं। कानूनी विषयों के लिए कृपया किसी योग्य अधिवक्ता से परामर्श करें।",
    ),
}


def _tokenize(question: str) -> list[str]:
    return [token for token in re.split(r"[^\wऀ-ॿ]+", question.lower()) if token]


def _score_fact(fact: dict, tokens: list[str], question: str) -> float:
    score = 0.0
    lowered = question.lower()
    for tag in fact["tags"]:
        tag_lower = tag.lower()
        if " " in tag_lower:
            if tag_lower in lowered:
                score += 2.0
        elif tag_lower in tokens:
            score += 2.0
    # a light bonus for words shared with the fact text keeps near-miss phrasings working
    text_tokens = set(_tokenize(fact["text_en"]))
    score += 0.25 * len(text_tokens & set(tokens))
    return score


def _detect_topics(question: str, tokens: list[str]) -> dict:
    lowered = question.lower()
    areas = [area for area, words in AREA_TAGS.items()
             if any(w in tokens or (" " in w and w in lowered) for w in words)]
    planets = [planet for planet, words in PLANET_TAGS.items()
               if any(w in tokens for w in words)]
    topics = [topic for topic, words in TOPIC_TAGS.items()
              if any(w in tokens or (" " in w and w in lowered) for w in words)]
    return {"life_areas": areas, "planets": planets, "topics": topics}


def _refusal(reason: str, text_en: str, text_hi: str) -> dict:
    return {
        "answered": False, "refusal_reason": reason,
        "answer_en": text_en, "answer_hi": text_hi,
        "citations": [], "topics": {},
    }


def answer_question(question: str, chart: dict, forecast: dict | None = None, locale: str = "en") -> dict:
    question = (question or "").strip()
    if not question:
        return _refusal("empty", "Please ask a question about this chart.", "कृपया इस कुंडली के बारे में कोई प्रश्न पूछें।")

    if LONGEVITY_PATTERNS.search(question):
        return _refusal(
            "longevity",
            "I do not answer questions about lifespan or how long someone will live. Classical texts treat longevity as something no chart reading should pronounce on, and this tool will not estimate it. If you are worried about your health, please speak to a qualified doctor.",
            "मैं आयु या जीवन-अवधि से जुड़े प्रश्नों का उत्तर नहीं देता। शास्त्रीय ग्रंथ भी आयु-निर्णय को ऐसा विषय मानते हैं जिस पर कोई फलादेश निर्णय न दे, और यह उपकरण इसका अनुमान नहीं लगाएगा। यदि आप अपने स्वास्थ्य को लेकर चिंतित हैं, तो कृपया किसी योग्य चिकित्सक से बात करें।",
        )

    if MEDICAL_DECISION.search(question):
        return _refusal(
            "medical_decision",
            "A chart cannot diagnose a condition or tell you what to do about treatment. Please consult a qualified doctor. I can describe what the chart traditionally says about the health life area if that would help.",
            "कोई कुंडली न तो रोग की पहचान कर सकती है और न ही उपचार के बारे में बता सकती है। कृपया किसी योग्य चिकित्सक से परामर्श करें। यदि उपयोगी हो तो मैं बता सकता हूँ कि कुंडली स्वास्थ्य क्षेत्र के बारे में परंपरागत रूप से क्या कहती है।",
        )

    if LEGAL_FINANCIAL_DECISION.search(question):
        return _refusal(
            "legal_financial_decision",
            "I will not tell you whether to make a specific investment or how a legal matter will turn out. Please consult a qualified financial professional or lawyer. I can describe what the chart traditionally says about the wealth life area instead.",
            "मैं यह नहीं बताऊंगा कि कोई विशेष निवेश करें या किसी कानूनी मामले का परिणाम क्या होगा। कृपया किसी योग्य वित्तीय विशेषज्ञ या अधिवक्ता से परामर्श करें। इसके बजाय मैं बता सकता हूँ कि कुंडली धन-क्षेत्र के बारे में परंपरागत रूप से क्या कहती है।",
        )

    tokens = _tokenize(question)
    topics = _detect_topics(question, tokens)
    facts = build_fact_index(chart, forecast)

    if GEMSTONE_PURCHASE.search(question):
        gemstone_facts = [f for f in facts if f["category"] == "remedy" and "gemstone" in f["text_en"].lower()]
        if not gemstone_facts:
            return _refusal(
                "no_gemstone_indicated",
                "No gemstone is indicated for this chart, so there is nothing here for you to buy. Gemstones are only ever suggested to strengthen a planet that is a functional benefic for the chart, never to pacify a difficult one, and they are always optional. The free remedies - conduct, mantra and daan - come first in any case. If you are still considering a stone, please consult a qualified astrologer rather than acting on this app alone.",
                "इस कुंडली के लिए कोई रत्न संकेतित नहीं है, अतः यहाँ खरीदने योग्य कुछ नहीं है। रत्न केवल उस ग्रह को बल देने हेतु सुझाया जाता है जो कुंडली के लिए कार्यात्मक शुभ हो, किसी कठिन ग्रह को शांत करने हेतु कभी नहीं, और वह सदैव वैकल्पिक होता है। वैसे भी निःशुल्क उपाय - आचरण, मंत्र और दान - सर्वप्रथम हैं। यदि फिर भी आप रत्न पर विचार कर रहे हैं, तो कृपया केवल इस ऐप के आधार पर नहीं, किसी योग्य ज्योतिषी से परामर्श करें।",
            )
        selected = gemstone_facts[:MAX_FACTS]
        preface_en = "Gemstones are optional and always come after the free remedies here. Where one is suggested, it is only to strengthen a functional benefic, and you should consult a qualified astrologer before buying anything:"
        preface_hi = "रत्न वैकल्पिक हैं और यहाँ सदैव निःशुल्क उपायों के बाद आते हैं। जहाँ सुझाया गया है, वह केवल कार्यात्मक शुभ ग्रह को बल देने हेतु है, और कुछ भी खरीदने से पहले किसी योग्य ज्योतिषी से परामर्श करें:"
        return _compose(preface_en, preface_hi, selected, topics, locale, extra_notes=[])

    scored = sorted(((_score_fact(f, tokens, question), f) for f in facts), key=lambda pair: -pair[0])
    relevant = [fact for score, fact in scored if score >= MIN_RELEVANCE][:MAX_FACTS]

    if not relevant:
        return _refusal(
            "not_in_chart_data",
            "I could not find anything in this chart's computed data that answers that. I can only answer from the chart, its rule results, remedies and forecast - not from general knowledge. Try asking about a life area (career, marriage, health, wealth, children, education, family, spirituality), a planet, or the months ahead.",
            "इस कुंडली के परिकलित आंकड़ों में मुझे ऐसा कुछ नहीं मिला जो इसका उत्तर दे। मैं केवल कुंडली, उसके नियम-परिणामों, उपायों और पूर्वानुमान से उत्तर दे सकता हूँ - सामान्य ज्ञान से नहीं। किसी जीवन-क्षेत्र (करियर, विवाह, स्वास्थ्य, धन, संतान, शिक्षा, परिवार, आध्यात्मिकता), किसी ग्रह, या आने वाले महीनों के बारे में पूछकर देखें।",
        )

    notes = []
    if "health" in topics["life_areas"]:
        notes.append(PROFESSIONAL_TOPICS["health"])
    if "wealth" in topics["life_areas"]:
        notes.append(PROFESSIONAL_TOPICS["wealth"])

    preface_en = "Here is what this chart's computed data says:"
    preface_hi = "इस कुंडली के परिकलित आंकड़े यह कहते हैं:"
    return _compose(preface_en, preface_hi, relevant, topics, locale, extra_notes=notes)


def _compose(preface_en: str, preface_hi: str, facts: list[dict], topics: dict,
             locale: str, extra_notes: list[tuple[str, str]]) -> dict:
    body_en = " ".join(fact["text_en"] for fact in facts)
    body_hi = " ".join(fact["text_hi"] for fact in facts)

    answer_en = f"{preface_en} {body_en}"
    answer_hi = f"{preface_hi} {body_hi}"
    for note_en, note_hi in extra_notes:
        answer_en += f" {note_en}"
        answer_hi += f" {note_hi}"

    # A retrieved fact should never carry fear language (the rule texts are tested for
    # it), but if one ever did, withhold rather than surface it.
    offenders = find_banned_words(answer_en)
    if offenders:
        return _refusal(
            "withheld_unsafe_text",
            "I found related information in the chart but withheld it because its wording did not meet this app's language standards. Please report this - it is a bug in the rule text, not in your chart.",
            "मुझे कुंडली में संबंधित जानकारी मिली, परंतु उसकी भाषा इस ऐप के मानकों पर खरी न उतरने के कारण उसे रोक दिया गया। कृपया इसकी सूचना दें - यह नियम-पाठ की त्रुटि है, आपकी कुंडली की नहीं।",
        )

    return {
        "answered": True,
        "refusal_reason": None,
        "answer_en": answer_en,
        "answer_hi": answer_hi,
        "citations": [
            {"id": fact["id"], "category": fact["category"], "source": fact["source"],
             "source_status": fact["source_status"]}
            for fact in facts
        ],
        "topics": topics,
    }
