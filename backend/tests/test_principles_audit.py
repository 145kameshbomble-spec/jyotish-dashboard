"""Automated audit against docs/PRINCIPLES.md.

Every principle that can be checked mechanically is checked here, so "we follow our
principles" is a build failure when it stops being true rather than a claim in a README.
Principles that cannot be automated (e.g. "accuracy first" needs Jagannatha Hora
comparison) are listed in the launch checklist as human tasks instead.
"""
from __future__ import annotations

import json
import re
from datetime import date, datetime
from pathlib import Path

import pytest

from backend.ask.engine import answer_question
from backend.engine.chart import build_chart
from backend.forecast.monthly_score import forecast_life_areas
from backend.remedies.engine import dosha_remedies, planet_remedies
from backend.rules.banned_words import (
    BANNED_WORDS,
    HINDI_BANNED_WORDS,
    find_banned_words,
    find_fear_language,
    find_hindi_banned_words,
)
from backend.rules.engine import DOSHA_RULES, YOGA_RULES, evaluate_doshas, evaluate_yogas
from backend.rules.readings import all_readings
from backend.rules.synthesis import all_life_areas

REPO = Path(__file__).resolve().parents[2]

CHARTS = [
    ("A", datetime(1990, 8, 21, 5, 58), 12.9716, 77.5946, "Asia/Kolkata"),
    ("B", datetime(2000, 2, 29, 6, 45), 13.0827, 80.2707, "Asia/Kolkata"),
    ("C", datetime(1985, 12, 3, 19, 10), 28.6139, 77.2090, "Asia/Kolkata"),
    ("D", datetime(1978, 11, 23, 14, 20), -33.8688, 151.2093, "Australia/Sydney"),
]


def _full_chart(name, when, lat, lon, tz):
    chart = build_chart(name=name, birth_local=when, latitude=lat, longitude=lon, timezone_name=tz)
    chart["yogas"] = evaluate_yogas(chart)
    chart["doshas"] = evaluate_doshas(chart)
    chart["readings"] = all_readings(chart)
    chart["life_areas"] = all_life_areas(chart)
    chart["remedies"] = {"planets": planet_remedies(chart), "doshas": dosha_remedies(chart)}
    return chart


FULL_CHARTS = [_full_chart(*spec) for spec in CHARTS]


def _collect_bilingual_text(node) -> list[str]:
    """Every `*_en` / `*_hi` string anywhere under `node`.

    Walked generically rather than by naming fields: the earlier hand-written version
    listed `supporting_factors_en` but not `_hi`, and `remedy_en` but not `remedy_hi`,
    so roughly half the Hindi output was never scanned at all. A new bilingual field
    now joins the audit automatically instead of silently escaping it.
    """
    texts: list[str] = []
    if isinstance(node, dict):
        for key, value in node.items():
            if isinstance(value, str):
                if key.endswith(("_en", "_hi")):
                    texts.append(value)
            else:
                texts += _collect_bilingual_text(value)
    elif isinstance(node, list):
        for item in node:
            if isinstance(item, str):
                texts.append(item)
            else:
                texts += _collect_bilingual_text(item)
    return texts


def _all_user_facing_text(chart) -> list[str]:
    texts: list[str] = []
    for section in ("yogas", "doshas", "readings", "life_areas", "remedies"):
        texts += _collect_bilingual_text(chart[section])
    return [t for t in texts if t]


# --- "No fear language." -------------------------------------------------

def test_principle_no_fear_language_anywhere_user_facing():
    """Scans both languages. `_all_user_facing_text` returns Hindi strings too, and for a
    long time only the English list ran against them - so a Hindi fear word would have
    shipped unnoticed even though its English counterpart was banned."""
    offenders = {}
    for chart in FULL_CHARTS:
        for text in _all_user_facing_text(chart):
            found = find_fear_language(text)
            if found:
                offenders[text[:80]] = found
    assert offenders == {}, f"fear language found: {offenders}"


def test_principle_no_fear_language_in_forecast_or_ask():
    chart = FULL_CHARTS[0]
    forecast = forecast_life_areas(chart, start=date(2027, 1, 1), months=6)
    texts = []
    for months in forecast["areas"].values():
        for entry in months:
            texts += entry["reasons_en"] + entry.get("reasons_hi", [])
    questions = ["What about my career?", "How is my health?", "When will I die?", "Any remedies?",
                 "मेरा करियर कैसा रहेगा?", "क्या मुझे रत्न पहनना चाहिए?", "मेरी आयु कितनी है?"]
    for question in questions:
        answer = answer_question(question, chart, forecast)
        texts += [answer["answer_en"], answer["answer_hi"]]

    offenders = {t[:80]: find_fear_language(t) for t in texts if find_fear_language(t)}
    assert offenders == {}


def test_principle_no_fear_language_in_the_ui_strings_themselves():
    """The rule texts were scanned from the start; the interface copy around them was not."""
    offenders = {}
    for name in ("en.json", "hi.json"):
        messages = json.loads((REPO / "frontend" / "messages" / name).read_text(encoding="utf-8"))

        def walk(node, prefix=""):
            if isinstance(node, dict):
                for key, value in node.items():
                    walk(value, f"{prefix}.{key}" if prefix else key)
            elif isinstance(node, str):
                found = find_fear_language(node)
                if found:
                    offenders[f"{name}:{prefix}"] = found

        walk(messages)
    assert offenders == {}, f"fear language in UI copy: {offenders}"


def test_the_bilingual_scan_actually_reaches_hindi_text():
    """Guards the guard: if `_all_user_facing_text` stopped collecting Hindi, every
    fear-language assertion above would keep passing while covering nothing."""
    texts = _all_user_facing_text(FULL_CHARTS[0])
    devanagari = [t for t in texts if re.search(r"[ऀ-ॿ]", t)]
    assert len(texts) > 200, f"only {len(texts)} strings collected"
    assert len(devanagari) > 80, f"only {len(devanagari)} Hindi strings collected"


def test_hindi_fear_scanner_does_not_fire_on_legitimate_text():
    """Each of these is real text from this codebase that a substring scan flags wrongly."""
    # "नाश" (destruction) is a substring of "कल्पनाशील" (imaginative)
    assert find_hindi_banned_words("कल्पनाशील, करुणामय और सहज-बोधी स्वभाव।") == []
    # "मृत्यु" is a substring of the Mahamrityunjaya mantra's name
    assert find_hindi_banned_words("महामृत्युंजय मंत्र का जाप करें।") == []
    # "पाप ग्रह" is simply the classical term for a malefic planet
    assert find_hindi_banned_words("पाप ग्रह लग्न को घेरे हुए हैं।") == []
    # negated misfortune is the calm framing the principle asks for
    assert find_hindi_banned_words("यह कोई निश्चित दुर्भाग्य नहीं है।") == []


def test_hindi_fear_scanner_does_fire_on_actual_fear_language():
    assert "विनाश" in find_hindi_banned_words("इस दशा में विनाश होगा।")
    assert "मौत" in find_hindi_banned_words("मौत निकट है।")
    assert "श्राप" in find_hindi_banned_words("यह पूर्वजों का श्राप है।")
    # the same word that is fine under negation is not fine asserted plainly
    assert "दुर्भाग्य" in find_hindi_banned_words("यह निश्चित दुर्भाग्य है।")
    assert len(HINDI_BANNED_WORDS) >= 10


# --- "Gemstones only to strengthen a functional benefic." ----------------

def test_principle_gemstone_only_for_a_functional_benefic_being_strengthened():
    for chart in FULL_CHARTS:
        for card in chart["remedies"]["planets"]:
            has_gemstone = any(tier["type"] == "optional_gemstone" for tier in card["tiers"])
            if has_gemstone:
                assert card["action"] == "strengthen"
                assert chart["functional_nature"][card["planet"]]["role"] in ("benefic", "yogakaraka")


# --- "Free remedies first." ----------------------------------------------

def test_principle_free_remedies_come_first_and_gemstones_are_labelled_optional():
    for chart in FULL_CHARTS:
        for card in chart["remedies"]["planets"]:
            tiers = card["tiers"]
            assert tiers[0]["type"] == "free_behavioural"
            assert {"free_behavioural", "free_mantra", "low_cost"} <= {t["type"] for t in tiers}
            for tier in tiers:
                if tier["type"] == "optional_gemstone":
                    assert "optional" in tier["remedy_en"].lower()
                    assert "consult" in tier["remedy_en"].lower()


# --- "Doshas are always checked with their cancellation rules." ----------

def test_principle_every_dosha_defines_or_explicitly_waives_cancellations():
    for rule in DOSHA_RULES:
        assert "cancellations" in rule, f"{rule['id']} has no cancellations key"
    cancellable = [r for r in DOSHA_RULES if r["cancellations"]]
    assert cancellable, "at least some doshas must carry classical cancellations"
    for rule in cancellable:
        assert rule.get("cancelled_text_en"), f"{rule['id']} can cancel but has no cancelled text"


# --- "Never invent sources." ---------------------------------------------

def test_principle_no_rule_claims_a_chapter_or_verse_it_has_not_verified():
    for rule in YOGA_RULES + DOSHA_RULES:
        source = rule["source"]
        if rule["source_status"] != "verified":
            assert source["chapter"] is None, f"{rule['id']} cites a chapter but is not verified"
            assert source["verse"] is None, f"{rule['id']} cites a verse but is not verified"


def test_principle_numerology_compound_meanings_are_not_invented():
    from backend.numerology.chaldean import COMPOUND_MEANINGS
    assert all(v["meaning_en"] is None for v in COMPOUND_MEANINGS.values())


# --- "Health / legal / money topics refer to a professional." ------------

def test_principle_professional_advice_note_on_health_and_money():
    for chart in FULL_CHARTS:
        for area in ("health", "wealth"):
            assert chart["life_areas"][area]["professional_advice_en"]
            assert chart["life_areas"][area]["professional_advice_hi"]

    chart = FULL_CHARTS[0]
    for question, expected in [("Should I stop my medication?", "qualified doctor"),
                               ("Should I invest in stocks?", "qualified financial professional"),
                               ("Will I win the court case?", "lawyer")]:
        answer = answer_question(question, chart)["answer_en"]
        assert expected in answer, f"{question!r} should refer to a professional"


# --- "Customer-first, non-commercial. No upsells, no ads, no trackers." --

FORBIDDEN_COMMERCIAL = re.compile(
    r"\b(buy now|upgrade to pro|premium plan|subscribe for|paid consultation|"
    r"book a (paid )?consultation|special offer|discount|limited time)\b", re.IGNORECASE)


def test_principle_no_upsell_language_in_any_user_facing_text():
    offenders = []
    for chart in FULL_CHARTS:
        for text in _all_user_facing_text(chart):
            if FORBIDDEN_COMMERCIAL.search(text):
                offenders.append(text[:80])
    assert offenders == []


TRACKER_HOSTS = re.compile(
    r"(google-analytics|googletagmanager|gtag\(|facebook\.net|connect\.facebook|"
    r"doubleclick|hotjar|mixpanel|segment\.com|fullstory|clarity\.ms)", re.IGNORECASE)


def test_principle_no_third_party_trackers_or_ad_sdks_in_the_frontend():
    offenders = []
    for path in (REPO / "frontend").rglob("*"):
        if path.is_dir() or "node_modules" in path.parts or ".next" in path.parts:
            continue
        if path.suffix not in {".ts", ".tsx", ".js", ".jsx", ".json", ".css", ".html"}:
            continue
        if path.name == "package-lock.json":
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        if TRACKER_HOSTS.search(text):
            offenders.append(str(path.relative_to(REPO)))
    assert offenders == [], f"tracker references found in {offenders}"


def test_principle_frontend_has_no_analytics_or_ad_dependencies():
    package = json.loads((REPO / "frontend" / "package.json").read_text(encoding="utf-8"))
    declared = {**package.get("dependencies", {}), **package.get("devDependencies", {})}
    suspicious = [name for name in declared
                  if re.search(r"(analytics|gtag|segment|mixpanel|hotjar|facebook|ads?-)", name, re.I)]
    assert suspicious == [], f"analytics/ad packages declared: {suspicious}"


# --- "Privacy: birth data encrypted at rest." ----------------------------

def test_principle_every_birth_field_on_a_saved_profile_is_encrypted():
    from backend.accounts.models import Profile
    columns = set(Profile.__table__.columns.keys())
    for field in Profile.ENCRYPTED_FIELDS:
        assert f"{field}_encrypted" in columns, f"{field} must be stored encrypted"
        assert field not in columns, f"{field} must not also be stored in the clear"


# --- "License: AGPL-3.0." ------------------------------------------------

def test_principle_licence_is_agpl():
    licence = (REPO / "LICENSE").read_text(encoding="utf-8", errors="ignore")
    assert "GNU AFFERO GENERAL PUBLIC LICENSE" in licence.upper()


# --- "Bilingual." --------------------------------------------------------

def test_principle_ui_strings_are_complete_in_both_languages():
    en = json.loads((REPO / "frontend" / "messages" / "en.json").read_text(encoding="utf-8"))
    hi = json.loads((REPO / "frontend" / "messages" / "hi.json").read_text(encoding="utf-8"))

    def flatten(node, prefix=""):
        keys = set()
        for key, value in node.items():
            path = f"{prefix}.{key}" if prefix else key
            keys |= flatten(value, path) if isinstance(value, dict) else {path}
        return keys

    missing = flatten(en) - flatten(hi)
    extra = flatten(hi) - flatten(en)
    assert missing == set(), f"Hindi is missing: {sorted(missing)}"
    assert extra == set(), f"Hindi has keys English does not: {sorted(extra)}"


# --- "License: AGPL-3.0" - the network source offer (AGPL section 13) ----

def _messages(name):
    return json.loads((REPO / "frontend" / "messages" / name).read_text(encoding="utf-8"))


def test_agpl_source_offer_is_reachable_from_every_page():
    """AGPL section 13: users interacting with this over a network must be offered the
    corresponding source. A footer link on every page is how that offer is made, so the
    footer and the /about page it falls back to both have to exist."""
    chrome = (REPO / "frontend" / "components" / "SiteChrome.tsx").read_text(encoding="utf-8")
    assert "NEXT_PUBLIC_SOURCE_URL" in chrome
    assert "/about#source" in chrome, "the footer must still offer the source when no URL is set"

    page = (REPO / "frontend" / "app" / "page.tsx").read_text(encoding="utf-8")
    assert "SiteFooter" in page, "the dashboard itself must carry the footer"

    for route in ("about", "privacy", "terms"):
        assert (REPO / "frontend" / "app" / route / "page.tsx").exists(), f"/{route} is missing"

    for name in ("en.json", "hi.json"):
        footer = _messages(name)["footer"]
        assert footer["sourceCode"] and footer["about"] and footer["privacy"] and footer["terms"]
        assert "AGPL-3.0" in footer["licence"]


def test_about_page_states_the_licence_and_the_swiss_ephemeris_terms():
    about = _messages("en.json")["about"]
    assert "GNU Affero General Public License" in about["licenceBody"]
    assert "AGPL-3.0" in about["licenceBody"]
    # Swiss Ephemeris is dual-licensed; using it under the AGPL is why this project is
    # AGPL. Saying so is both a courtesy and the thing that makes our licence make sense.
    assert "Swiss Ephemeris" in about["ephemerisBody"]
    assert "Astrodienst" in about["ephemerisBody"]
    assert "AGPL" in about["ephemerisBody"]
    hi = _messages("hi.json")["about"]
    assert "AGPL" in hi["licenceBody"] and "स्विस एफेमेरिस" in hi["ephemerisBody"]


def test_terms_page_says_astrology_is_guidance_and_points_to_professionals():
    terms = _messages("en.json")["terms"]
    assert "not certainty" in terms["natureTitle"].lower()
    assert "not a prediction of fact" in terms["natureBody"]
    body = terms["decisionsBody"]
    for professional in ("qualified doctor", "lawyer", "qualified financial professional"):
        assert professional in body, f"terms must point health/legal/money at a {professional}"
    assert "without warranty" in terms["accuracyBody"]
    assert _messages("hi.json")["terms"]["decisionsBody"]


def test_privacy_policy_covers_what_is_stored_and_how_to_remove_it():
    policy = _messages("en.json")["privacyPolicy"]
    assert "without an account" in policy["summary"]
    assert "local storage" in policy["storageBody"]
    assert "never sold" in policy["summary"] and "never shared" in policy["summary"]
    assert "export" in policy["rightsBody"].lower() and "delete" in policy["rightsBody"].lower()
    # no analytics/advertising claim must appear, and must stay true - the tracker tests
    # above are what keep it honest
    assert "no advertising or analytics cookies" in policy["storageBody"].lower()


def test_the_legal_pages_contain_no_upsell_language():
    for name in ("en.json", "hi.json"):
        messages = _messages(name)
        for group in ("footer", "about", "terms", "privacyPolicy"):
            for key, text in messages[group].items():
                assert not FORBIDDEN_COMMERCIAL.search(text), f"{name}:{group}.{key}"


def test_banned_word_list_is_actually_enforced_somewhere():
    """Guards the guard: if the list were emptied, every fear-language test above would
    pass vacuously."""
    assert len(BANNED_WORDS) >= 15
    assert find_banned_words("this will be a disaster") == ["disaster"]
