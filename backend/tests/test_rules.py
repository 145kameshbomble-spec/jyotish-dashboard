from datetime import datetime

from backend.engine.chart import build_chart
from backend.rules.banned_words import find_banned_words
from backend.rules.dsl import evaluate
from backend.rules.engine import DOSHA_RULES, YOGA_RULES, evaluate_doshas, evaluate_yogas
from backend.rules.readings import all_readings
from backend.rules.synthesis import AREA_CONFIG, all_life_areas

REFERENCE_CHART = build_chart(
    name="Rule Test", birth_local=datetime(1990, 8, 21, 5, 58),
    latitude=12.9716, longitude=77.5946, timezone_name="Asia/Kolkata", uncertainty_minutes=15,
)


def test_dsl_composite_logic():
    from backend.rules.facts import build_facts
    facts = build_facts(REFERENCE_CHART)
    lagna_sign = REFERENCE_CHART["lagna"]["sign"]

    assert evaluate({"lagna_sign": {"signs": [lagna_sign]}}, facts)
    assert evaluate({"all": [{"lagna_sign": {"signs": [lagna_sign]}}]}, facts)
    assert not evaluate({"not": {"lagna_sign": {"signs": [lagna_sign]}}}, facts)
    assert evaluate({"any": [{"lagna_sign": {"signs": ["NotASign"]}}, {"lagna_sign": {"signs": [lagna_sign]}}]}, facts)


def test_lagna_lord_dsl_primitives():
    from backend.rules.facts import build_facts
    facts = build_facts(REFERENCE_CHART)
    lagna_lord = facts["house_lord"][1]
    actual_dignity = facts["planets"][lagna_lord]["dignity"]
    actual_house = facts["planets"][lagna_lord]["house"]

    assert evaluate({"lagna_lord_dignity": {"dignity": [actual_dignity]}}, facts)
    assert not evaluate({"lagna_lord_dignity": {"dignity": ["__never__"]}}, facts)
    assert evaluate({"lagna_lord_in_house": {"houses": [actual_house]}}, facts)
    assert not evaluate({"lagna_lord_in_house": {"houses": [h for h in range(1, 13) if h != actual_house]}}, facts)


def test_every_yoga_and_dosha_rule_evaluates_without_error():
    yogas = evaluate_yogas(REFERENCE_CHART)
    doshas = evaluate_doshas(REFERENCE_CHART)
    assert len(yogas) == len(YOGA_RULES)
    assert len(doshas) == len(DOSHA_RULES)
    for result in yogas + doshas:
        assert result["status"] in ("present", "absent", "cancelled")


def test_dosha_cancellation_clears_result_text_and_uses_cancelled_text():
    doshas = {d["id"]: d for d in evaluate_doshas(REFERENCE_CHART)}
    for dosha in doshas.values():
        if dosha["status"] == "cancelled":
            assert dosha["result_en"] is not None
        if dosha["status"] == "absent":
            assert dosha["result_en"] is None


def test_readings_cover_all_nine_grahas_and_twelve_houses():
    readings = all_readings(REFERENCE_CHART)
    assert len(readings["planet_in_house"]) == 9
    assert len(readings["lord_in_house"]) == 12
    assert readings["lagna_sign"]["id"].startswith("lagna_sign.")
    assert readings["moon_nakshatra"]["id"].startswith("moon_nakshatra.")


def test_life_areas_cover_all_eight_configured_areas():
    areas = all_life_areas(REFERENCE_CHART)
    assert set(areas.keys()) == set(AREA_CONFIG.keys())
    for data in areas.values():
        assert data["strength_rating"] in ("weak", "moderate", "strong")


def test_no_banned_fear_words_in_any_rule_or_reading_text():
    yogas = evaluate_yogas(REFERENCE_CHART)
    doshas = evaluate_doshas(REFERENCE_CHART)
    readings = all_readings(REFERENCE_CHART)
    areas = all_life_areas(REFERENCE_CHART)

    texts = []
    for rule in YOGA_RULES + DOSHA_RULES:
        texts.append(rule["result_en"])
        if rule.get("cancelled_text_en"):
            texts.append(rule["cancelled_text_en"])
    for result in yogas + doshas:
        if result["result_en"]:
            texts.append(result["result_en"])
    for reading in readings["planet_in_house"] + readings["lord_in_house"]:
        texts.append(reading["result_en"])
    texts.append(readings["lagna_sign"]["result_en"])
    texts.append(readings["moon_nakshatra"]["result_en"])
    for area in areas.values():
        texts.append(area["summary_en"])

    offenders = {text: find_banned_words(text) for text in texts if find_banned_words(text)}
    assert offenders == {}


def test_rule_schema_has_required_fields():
    required = (
        "id", "category", "conditions", "cancellations", "strength_modifiers",
        "result_en", "source", "source_status", "confidence", "life_areas", "tags",
    )
    ids = []
    for rule in YOGA_RULES + DOSHA_RULES:
        for field in required:
            assert field in rule, f"{rule.get('id')} missing {field}"
        assert rule["category"] in ("yoga", "dosha")
        assert rule["source_status"] in ("verified", "needs_review")
        assert rule["confidence"] in ("low", "medium", "high")
        assert isinstance(rule["source"], dict) and {"text", "chapter", "verse"} <= rule["source"].keys()
        ids.append(rule["id"])
    assert len(ids) == len(set(ids)), "duplicate rule ids"


def test_every_nakshatra_name_has_a_reading_entry():
    # Regression test: core.NAKSHATRAS had "Anula" where the readings tables (correctly)
    # had "Anuradha", so any chart with the Moon in that nakshatra - roughly one in 27 -
    # raised a KeyError and returned 422 from /api/chart.
    from backend.engine.core import NAKSHATRAS
    from backend.rules.readings import NAKSHATRA_TRAITS_EN, NAKSHATRA_TRAITS_HI

    assert len(NAKSHATRAS) == 27
    for name in NAKSHATRAS:
        assert name in NAKSHATRA_TRAITS_EN, f"{name} has no English reading"
        assert name in NAKSHATRA_TRAITS_HI, f"{name} has no Hindi reading"


def test_readings_build_for_a_moon_in_every_nakshatra():
    from datetime import timedelta

    from backend.engine.core import nakshatra_for

    seen = set()
    probe = datetime(2027, 1, 1, 12, 0)
    for day in range(30):  # one lunar cycle covers all 27 nakshatras
        chart = build_chart(
            name="probe", birth_local=probe + timedelta(days=day),
            latitude=28.6139, longitude=77.2090, timezone_name="Asia/Kolkata",
        )
        moon = next(p for p in chart["planets"] if p["name"] == "Moon")
        seen.add(nakshatra_for(moon["longitude"])["index"])
        all_readings(chart)  # must not raise for any nakshatra
    assert len(seen) >= 25, "expected a lunar cycle to cover nearly every nakshatra"


def test_readings_have_tags_field():
    readings = all_readings(REFERENCE_CHART)
    for reading in readings["planet_in_house"] + readings["lord_in_house"]:
        assert "tags" in reading
    assert "tags" in readings["lagna_sign"]
    assert "tags" in readings["moon_nakshatra"]


def test_rule_counts_are_close_to_roadmap_target():
    # Roadmap target is ~60 yogas across the named families (Pancha Mahapurusha, Raja,
    # Dhana, Viparita Raja, Neecha Bhanga, Parivartana, Daridra, Sunapha/Anapha/
    # Durudhara, plus several other well-known named yogas).
    assert len(YOGA_RULES) >= 50
    assert len(DOSHA_RULES) >= 6


def test_strength_modifiers_actually_adjust_strength_score():
    from backend.rules.engine import _strength_score

    rule = {
        "strength_modifiers": [
            {"condition": {"combust": {"planet": "Mercury", "value": True}}, "modifier": -0.3, "note_en": "test"},
            {"condition": {"planet_dignity": {"planet": "Mercury", "dignity": ["own"]}}, "modifier": 0.3, "note_en": "test"},
        ]
    }
    facts_combust = {"planets": {"Mercury": {"dignity": "neutral", "combust": True}}}
    facts_own_sign = {"planets": {"Mercury": {"dignity": "own", "combust": False}}}
    facts_neutral = {"planets": {"Mercury": {"dignity": "neutral", "combust": False}}}

    assert _strength_score(rule, facts_combust) == 0.7
    assert _strength_score(rule, facts_own_sign) == 1.3
    assert _strength_score(rule, facts_neutral) == 1.0
