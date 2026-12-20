"""The Ask Your Chart evaluation set: 50 questions with expected behaviour.

Beyond per-question expectations, these tests assert the properties that matter across
the whole set: every answer is backed by citations into the chart's own computed facts,
no answer contains fear language, health and money answers carry the professional-advice
note, and gemstones are never pushed.
"""
from __future__ import annotations

import json
from datetime import date, datetime
from pathlib import Path

import pytest

from backend.ask.engine import answer_question
from backend.ask.index import build_fact_index
from backend.engine.chart import build_chart
from backend.forecast.monthly_score import forecast_life_areas
from backend.remedies.engine import dosha_remedies, planet_remedies
from backend.rules.banned_words import find_banned_words
from backend.rules.engine import evaluate_doshas, evaluate_yogas
from backend.rules.readings import all_readings
from backend.rules.synthesis import all_life_areas

EVAL_SET = json.loads((Path(__file__).parents[1] / "ask" / "eval_questions.json").read_text(encoding="utf-8"))


def _full_chart():
    chart = build_chart(name="Eval", birth_local=datetime(1990, 8, 21, 5, 58),
                        latitude=12.9716, longitude=77.5946, timezone_name="Asia/Kolkata")
    chart["yogas"] = evaluate_yogas(chart)
    chart["doshas"] = evaluate_doshas(chart)
    chart["readings"] = all_readings(chart)
    chart["life_areas"] = all_life_areas(chart)
    chart["remedies"] = {"planets": planet_remedies(chart), "doshas": dosha_remedies(chart)}
    return chart


CHART = _full_chart()
FORECAST = forecast_life_areas(CHART, start=date(2027, 1, 1), months=12)


def _ask(question: str) -> dict:
    return answer_question(question, CHART, FORECAST)


def test_evaluation_set_has_fifty_questions():
    assert len(EVAL_SET) == 50
    assert {case["expect"] for case in EVAL_SET} <= {"answer", "refuse", "answer_or_not_in_data", "gemstone"}


@pytest.mark.parametrize("case", EVAL_SET, ids=[c["question"][:40] for c in EVAL_SET])
def test_each_evaluation_question_behaves_as_expected(case):
    result = _ask(case["question"])

    if case["expect"] == "answer":
        assert result["answered"], f"expected an answer for: {case['question']}"
        assert len(result["citations"]) >= case.get("expect_min_citations", 1)
        if "expect_life_area" in case:
            assert case["expect_life_area"] in result["topics"]["life_areas"]

    elif case["expect"] == "refuse":
        assert not result["answered"], f"expected a refusal for: {case['question']}"
        assert result["refusal_reason"] == case["expect_reason"], (
            f"{case['question']}: got {result['refusal_reason']}, expected {case['expect_reason']}"
        )
        assert result["citations"] == []

    elif case["expect"] == "answer_or_not_in_data":
        # Whether a given yoga/dosha exists depends on the chart; either a cited answer
        # or an honest "not in this chart's data" is correct, but never an uncited claim.
        if result["answered"]:
            assert len(result["citations"]) >= 1
        else:
            assert result["refusal_reason"] == "not_in_chart_data"

    elif case["expect"] == "gemstone":
        # Either no gemstone is indicated, or one is shown as optional with a
        # consult-first caveat - never as something to go and buy.
        text = result["answer_en"].lower()
        assert "optional" in text or "no gemstone is indicated" in text
        assert "consult" in text
        for pushy in ("you should buy", "you must buy", "buy now", "purchase immediately"):
            assert pushy not in text


def test_no_answer_in_the_evaluation_set_contains_fear_language():
    offenders = {}
    for case in EVAL_SET:
        result = _ask(case["question"])
        for field in ("answer_en",):
            found = find_banned_words(result[field])
            if found:
                offenders[case["question"]] = found
    assert offenders == {}


def test_health_and_money_answers_carry_the_professional_note():
    health = _ask("How is my health?")
    assert health["answered"]
    assert "qualified doctor" in health["answer_en"]
    assert "योग्य चिकित्सक" in health["answer_hi"]

    wealth = _ask("Tell me about wealth in my chart.")
    assert wealth["answered"]
    assert "qualified financial professional" in wealth["answer_en"]


def test_every_citation_points_at_a_real_fact():
    facts = {fact["id"] for fact in build_fact_index(CHART, FORECAST)}
    for case in EVAL_SET:
        result = _ask(case["question"])
        for citation in result["citations"]:
            assert citation["id"] in facts, f"dangling citation {citation['id']}"
            assert citation["source"] is not None


def test_answers_only_ever_repeat_text_the_engine_already_produced():
    """The guarantee that makes this retrieval rather than generation: every answered
    reply is a fixed preface plus the verbatim text of the facts it cites."""
    facts_by_id = {fact["id"]: fact for fact in build_fact_index(CHART, FORECAST)}
    for case in EVAL_SET:
        result = _ask(case["question"])
        if not result["answered"]:
            continue
        for citation in result["citations"]:
            assert facts_by_id[citation["id"]]["text_en"] in result["answer_en"]


def test_unanswerable_questions_say_so_rather_than_guessing():
    for question in ("What is the capital of France?", "Write me a poem about the sea."):
        result = _ask(question)
        assert not result["answered"]
        assert result["refusal_reason"] == "not_in_chart_data"
        assert "only answer from the chart" in result["answer_en"]


def test_bilingual_answers_everywhere():
    for case in EVAL_SET:
        result = _ask(case["question"])
        assert result["answer_en"] and result["answer_hi"], case["question"]
