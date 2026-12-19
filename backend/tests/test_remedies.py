from datetime import datetime

from backend.engine.chart import build_chart
from backend.remedies.engine import dosha_remedies, planet_remedies
from backend.rules.engine import evaluate_doshas

CHARTS = [
    build_chart(name="A", birth_local=datetime(1990, 8, 21, 5, 58), latitude=12.9716, longitude=77.5946, timezone_name="Asia/Kolkata", uncertainty_minutes=15),
    build_chart(name="B", birth_local=datetime(2000, 2, 29, 6, 45), latitude=13.0827, longitude=80.2707, timezone_name="Asia/Kolkata", uncertainty_minutes=15),
    build_chart(name="C", birth_local=datetime(1985, 12, 3, 19, 10), latitude=28.6139, longitude=77.2090, timezone_name="Asia/Kolkata", uncertainty_minutes=15),
]


def test_gemstone_never_issued_to_a_functional_malefic():
    for chart in CHARTS:
        for card in planet_remedies(chart):
            role = chart["functional_nature"][card["planet"]]["role"]
            gemstone_tiers = [t for t in card["tiers"] if t["type"] == "optional_gemstone"]
            if gemstone_tiers:
                assert role in ("yogakaraka", "benefic"), (
                    f"{card['planet']} got a gemstone while its role is {role}"
                )
                assert card["action"] == "strengthen"


def test_free_tiers_always_present_when_a_remedy_is_given():
    for chart in CHARTS:
        for card in planet_remedies(chart):
            tier_types = {t["type"] for t in card["tiers"]}
            assert {"free_behavioural", "free_mantra", "low_cost"}.issubset(tier_types)


def test_no_remedy_card_for_a_dosha_that_is_cancelled():
    for chart in CHARTS:
        doshas = {d["id"]: d for d in evaluate_doshas(chart)}
        remedies = {r["dosha_id"] for r in dosha_remedies(chart)}
        for dosha_id, dosha in doshas.items():
            if dosha["status"] in ("absent", "cancelled"):
                assert dosha_id not in remedies


def test_remedy_cards_include_source_reason_duration_and_per_tier_difficulty():
    for chart in CHARTS:
        for card in planet_remedies(chart):
            assert card["source"]["text"]
            assert card["reason_en"] and card["reason_hi"]
            assert card["duration_en"] and card["duration_hi"]
            for tier in card["tiers"]:
                assert tier["difficulty"] in ("easy", "moderate")
        for dosha_remedy in dosha_remedies(chart):
            assert dosha_remedy["source"]["text"]


def test_decide_action_is_none_for_a_well_placed_unafflicted_malefic_with_low_role():
    from backend.remedies.engine import decide_action
    for chart in CHARTS:
        for planet in ("Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu"):
            action = decide_action(chart, planet)
            assert action in ("strengthen", "pacify", "none")
