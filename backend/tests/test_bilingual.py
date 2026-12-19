"""Enforces the "Bilingual" principle structurally: anywhere the API emits an English
string under a `*_en` key, the matching `*_hi` key must exist and be non-empty.

This is the guard that keeps Hindi from silently drifting behind English as features
are added - it walks the real payloads of every major endpoint rather than checking a
hand-maintained list of fields.
"""
from __future__ import annotations

from datetime import date, datetime

from backend.engine.chart import build_chart
from backend.forecast.monthly_score import forecast_life_areas
from backend.matching.milan import milan
from backend.numerology.chaldean import report as numerology_report
from backend.rectification.engine import rectify
from backend.remedies.engine import dosha_remedies, planet_remedies
from backend.rules.engine import evaluate_doshas, evaluate_yogas
from backend.rules.readings import all_readings
from backend.rules.synthesis import all_life_areas

CHART_A = build_chart(name="A", birth_local=datetime(1990, 8, 21, 5, 58), latitude=12.9716, longitude=77.5946, timezone_name="Asia/Kolkata")
CHART_B = build_chart(name="B", birth_local=datetime(1992, 5, 14, 9, 20), latitude=19.0760, longitude=72.8777, timezone_name="Asia/Kolkata")


def _missing_hindi(node, path="") -> list[str]:
    """Every `<name>_en` needs a non-empty `<name>_hi` beside it. A deliberately empty
    English value (None) is allowed to pair with an empty Hindi one."""
    problems: list[str] = []
    if isinstance(node, dict):
        for key, value in node.items():
            if key.endswith("_en"):
                counterpart = key[:-3] + "_hi"
                here = f"{path}.{key}" if path else key
                if counterpart not in node:
                    problems.append(f"{here}: no {counterpart}")
                elif value and not node[counterpart]:
                    problems.append(f"{here}: {counterpart} is empty while English is set")
            problems.extend(_missing_hindi(value, f"{path}.{key}" if path else key))
    elif isinstance(node, list):
        for index, item in enumerate(node):
            problems.extend(_missing_hindi(item, f"{path}[{index}]"))
    return problems


def _full_chart(chart: dict) -> dict:
    enriched = dict(chart)
    enriched["yogas"] = evaluate_yogas(chart)
    enriched["doshas"] = evaluate_doshas(chart)
    enriched["readings"] = all_readings(chart)
    enriched["life_areas"] = all_life_areas(chart)
    enriched["remedies"] = {"planets": planet_remedies(chart), "doshas": dosha_remedies(chart)}
    return enriched


def test_chart_payload_is_fully_bilingual():
    assert _missing_hindi(_full_chart(CHART_A)) == []


def test_every_rule_in_the_rule_base_has_hindi_text():
    """Walks the rule SOURCE data rather than one chart's evaluated output. Six dosha
    rules shipped without Hindi for two phases precisely because they happened not to
    be present in the charts the other tests use - an evaluated payload only proves
    the rules that fired."""
    from backend.rules.engine import DOSHA_RULES, YOGA_RULES

    problems = []
    for rule in YOGA_RULES + DOSHA_RULES:
        if rule.get("result_en") and not rule.get("result_hi"):
            problems.append(f"{rule['id']}: no result_hi")
        if rule.get("cancelled_text_en") and not rule.get("cancelled_text_hi"):
            problems.append(f"{rule['id']}: no cancelled_text_hi")
    assert problems == []


def test_remedy_catalogue_is_fully_bilingual():
    from backend.remedies.catalogue import CATALOGUE

    problems = []
    for planet, entry in CATALOGUE.items():
        for key, value in entry.items():
            if key.endswith("_en") and value and not entry.get(key[:-3] + "_hi"):
                problems.append(f"{planet}.{key}")
        mantra = entry["mantra"]
        for key, value in mantra.items():
            if key.endswith("_en") and value and not mantra.get(key[:-3] + "_hi"):
                problems.append(f"{planet}.mantra.{key}")
    assert problems == []


def test_monthly_forecast_is_fully_bilingual():
    forecast = forecast_life_areas(_full_chart(CHART_A), start=date(2027, 1, 1), months=3)
    assert _missing_hindi(forecast) == []


def test_matching_is_fully_bilingual():
    assert _missing_hindi(milan(_full_chart(CHART_B), _full_chart(CHART_A))) == []


def test_rectification_is_fully_bilingual():
    result = rectify(
        date(1988, 5, 18), "10:00", "10:20", 27.7172, 85.3240, "Asia/Kathmandu",
        [{"type": "marriage", "date": "2016-11-24"}, {"type": "first_job", "date": "2012-07-02"}],
    )
    assert _missing_hindi(result) == []


def test_numerology_is_fully_bilingual():
    assert _missing_hindi(numerology_report("Cheiro", date(1988, 5, 18))) == []


def test_life_areas_carry_professional_advice_where_the_principle_requires_it():
    # docs/PRINCIPLES.md: health, legal and money topics show a note to consult a
    # qualified professional.
    areas = all_life_areas(CHART_A)
    for area in ("health", "wealth"):
        assert areas[area]["professional_advice_en"], f"{area} must carry a professional-advice note"
        assert areas[area]["professional_advice_hi"]
        assert "qualified" in areas[area]["professional_advice_en"]
    assert areas["career"]["professional_advice_en"] is None
