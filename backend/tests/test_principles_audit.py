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
from backend.rules.banned_words import BANNED_WORDS, find_banned_words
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


def _all_user_facing_text(chart) -> list[str]:
    texts = []
    for rule in chart["yogas"] + chart["doshas"]:
        texts += [t for t in (rule["result_en"], rule["result_hi"]) if t]
    readings = chart["readings"]
    for reading in readings["planet_in_house"] + readings["lord_in_house"]:
        texts += [reading["result_en"], reading["result_hi"]]
    texts += [readings["lagna_sign"]["result_en"], readings["moon_nakshatra"]["result_en"]]
    for area in chart["life_areas"].values():
        texts += [area["summary_en"], area["summary_hi"]]
        texts += area["supporting_factors_en"] + area["challenging_factors_en"]
    for card in chart["remedies"]["planets"]:
        texts += [card["reason_en"], card["duration_en"]]
        texts += [tier["remedy_en"] for tier in card["tiers"]]
    return [t for t in texts if t]


# --- "No fear language." -------------------------------------------------

def test_principle_no_fear_language_anywhere_user_facing():
    offenders = {}
    for chart in FULL_CHARTS:
        for text in _all_user_facing_text(chart):
            found = find_banned_words(text)
            if found:
                offenders[text[:80]] = found
    assert offenders == {}, f"fear language found: {offenders}"


def test_principle_no_fear_language_in_forecast_or_ask():
    chart = FULL_CHARTS[0]
    forecast = forecast_life_areas(chart, start=date(2027, 1, 1), months=6)
    texts = []
    for months in forecast["areas"].values():
        for entry in months:
            texts += entry["reasons_en"]
    questions = ["What about my career?", "How is my health?", "When will I die?", "Any remedies?"]
    texts += [answer_question(q, chart, forecast)["answer_en"] for q in questions]

    offenders = {t[:80]: find_banned_words(t) for t in texts if find_banned_words(t)}
    assert offenders == {}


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


def test_banned_word_list_is_actually_enforced_somewhere():
    """Guards the guard: if the list were emptied, every fear-language test above would
    pass vacuously."""
    assert len(BANNED_WORDS) >= 15
    assert find_banned_words("this will be a disaster") == ["disaster"]
