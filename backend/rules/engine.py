"""Loads the JSON rule base and evaluates it against a chart's facts."""
from __future__ import annotations

import json
from pathlib import Path

from .dsl import evaluate
from .facts import build_facts

_RULES_DIR = Path(__file__).resolve().parent


def _load(filename: str) -> list[dict]:
    with (_RULES_DIR / filename).open("r", encoding="utf-8") as handle:
        return json.load(handle)


YOGA_RULES = _load("data_yogas.json")
DOSHA_RULES = _load("data_doshas.json")

_STRENGTH_MIN, _STRENGTH_MAX = 0.2, 2.0


def _strength_score(rule: dict, facts: dict) -> float:
    """1.0 plus each matched strength_modifier's `modifier` value, clipped. A rule with
    no strength_modifiers (most of them) always scores exactly 1.0 - i.e. "no opinion
    beyond the base rule", not "known weak"."""
    score = 1.0
    for modifier in rule.get("strength_modifiers", []):
        if evaluate(modifier["condition"], facts):
            score += modifier["modifier"]
    return max(_STRENGTH_MIN, min(_STRENGTH_MAX, score))


def _rule_result(rule: dict, present: bool, cancelled: bool, strength_score: float) -> dict:
    status = "cancelled" if cancelled else ("present" if present else "absent")
    text_en = rule["result_en"]
    text_hi = rule["result_hi"] if "result_hi" in rule else None
    if cancelled and rule.get("cancelled_text_en"):
        text_en = rule["cancelled_text_en"]
        text_hi = rule.get("cancelled_text_hi", text_hi)
    return {
        "id": rule["id"],
        "category": rule["category"],
        "status": status,
        "result_en": text_en if status != "absent" else None,
        "result_hi": text_hi if status != "absent" else None,
        "strength_score": round(strength_score, 2) if status == "present" else None,
        "source": rule["source"],
        "source_status": rule["source_status"],
        "confidence": rule["confidence"],
        "life_areas": rule["life_areas"],
        "tags": rule["tags"],
    }


def _evaluate_rules(rules: list[dict], facts: dict) -> list[dict]:
    results = []
    for rule in rules:
        present = evaluate(rule["conditions"], facts)
        cancelled = present and any(evaluate(c, facts) for c in rule.get("cancellations", []))
        strength = _strength_score(rule, facts) if present and not cancelled else 1.0
        results.append(_rule_result(rule, present, cancelled, strength))
    return results


def evaluate_yogas(chart: dict) -> list[dict]:
    return _evaluate_rules(YOGA_RULES, build_facts(chart))


def evaluate_doshas(chart: dict) -> list[dict]:
    return _evaluate_rules(DOSHA_RULES, build_facts(chart))


def active_rule_ids_by_life_area(yogas: list[dict], doshas: list[dict]) -> dict[str, list[str]]:
    by_area: dict[str, list[str]] = {}
    for result in yogas + doshas:
        if result["status"] != "present":
            continue
        for area in result["life_areas"]:
            by_area.setdefault(area, []).append(result["id"])
    return by_area
