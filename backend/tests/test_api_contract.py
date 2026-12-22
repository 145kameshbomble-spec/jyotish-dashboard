"""The contract between this API and the frontend that reads it.

The two halves deploy independently - Vercel on a push, Render on its own schedule -
so for a window after every release, a new frontend is talking to an old backend or
the other way round. Nothing enforced that they agreed on anything. The frontend
reaches into roughly thirty fields of the chart response and most of those reads are
unguarded, so renaming one field would not degrade the page, it would white-screen it,
and the first anyone would know is a user telling us.

This file is the guard. Every path listed below is one the frontend actually reads.
Rename or remove one and this test fails on the developer's machine, before it can
reach anybody.

**Changing the API safely**

* Adding a field is always safe. The old frontend ignores it.
* Removing or renaming a field is a two-step job, never one: add the new name, move
  the frontend to it and deploy that, then remove the old name in a later release.
* Deploy the backend first. An additive backend change is safe for the old frontend;
  a frontend that expects a field the backend has not shipped yet is not.

If you are deliberately retiring a field, delete its line here in the same commit that
removes the last frontend read of it - never before.
"""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from backend.api.main import app

client = TestClient(app)

BIRTH = {
    "name": "Contract", "date_of_birth": "2000-02-29", "time_of_birth": "06:45",
    "latitude": 13.0827, "longitude": 80.2707, "timezone": "Asia/Kolkata",
    "time_uncertain_minutes": 10,
}

# Every path the frontend reads from POST /api/chart. Kept as dotted strings so the
# failure message names the exact field that went missing.
CHART_CONTRACT = [
    "name",
    "schema_version",
    "birth.datetime_local", "birth.datetime_utc", "birth.timezone",
    "birth.utc_offset", "birth.uncertainty_minutes",
    "lagna.sign", "lagna.degree",
    "panchang.nakshatra", "panchang.pada", "panchang.tithi.name", "panchang.vara",
    "panchang.yoga", "panchang.karana", "panchang.sunrise_utc", "panchang.sunset_utc",
    "dasha.mahadashas",
    "divisional_charts",
    "ashtakavarga.bav",
    "shadbala",
    "planets", "yogas", "doshas", "life_areas",
    "remedies.planets", "remedies.doshas",
    "birth_time_sensitivity",
    "plain_summary.paragraphs_en", "plain_summary.paragraphs_hi",
    "plain_summary.mahadasha_lord", "plain_summary.mahadasha_until",
    "plain_summary.tropical_sun_sign",
]

# Fields inside each repeated element, which the frontend maps over.
PLANET_FIELDS = ["name", "sign", "degree", "nakshatra", "pada", "house", "dignity", "retrograde"]
MAHADASHA_FIELDS = ["lord", "start", "end", "antardashas"]
LIFE_AREA_FIELDS = [
    "area", "title_en", "title_hi", "summary_en", "summary_hi", "strength_rating",
    "supporting_factors_en", "challenging_factors_en", "rule_ids", "related_rules",
    "professional_advice_en", "professional_advice_hi",
]
REMEDY_CARD_FIELDS = ["planet", "action", "reason_en", "reason_hi", "tiers", "source_status"]
REMEDY_TIER_FIELDS = ["type", "tier", "remedy_en", "remedy_hi", "difficulty"]


def _resolve(payload, dotted: str):
    node = payload
    for part in dotted.split("."):
        assert isinstance(node, dict), f"{dotted}: {part!r} is not reachable, got {type(node).__name__}"
        assert part in node, f"MISSING FIELD {dotted!r} - the frontend reads this and will crash without it"
        node = node[part]
    return node


@pytest.fixture(scope="module")
def chart():
    response = client.post("/api/chart", json=BIRTH)
    assert response.status_code == 200
    return response.json()


@pytest.mark.parametrize("path", CHART_CONTRACT)
def test_chart_response_still_has_the_field_the_frontend_reads(chart, path):
    value = _resolve(chart, path)
    assert value is not None, f"{path!r} is present but null"


def test_planet_entries_keep_their_shape(chart):
    assert len(chart["planets"]) == 9
    for planet in chart["planets"]:
        for field in PLANET_FIELDS:
            assert field in planet, f"planets[].{field} is read by the Planets table"


def test_mahadasha_entries_keep_their_shape(chart):
    assert chart["dasha"]["mahadashas"]
    for period in chart["dasha"]["mahadashas"]:
        for field in MAHADASHA_FIELDS:
            assert field in period, f"dasha.mahadashas[].{field} is read by the Dasha page"


def test_life_areas_keep_their_shape(chart):
    assert len(chart["life_areas"]) == 8
    for area in chart["life_areas"].values():
        for field in LIFE_AREA_FIELDS:
            assert field in area, f"life_areas[].{field} is read by the Life Areas page"


def test_remedy_cards_keep_their_shape(chart):
    for card in chart["remedies"]["planets"]:
        for field in REMEDY_CARD_FIELDS:
            assert field in card, f"remedies.planets[].{field} is read by the Remedies page"
        for tier in card["tiers"]:
            for field in REMEDY_TIER_FIELDS:
                assert field in tier, f"remedies.planets[].tiers[].{field} is read by the Remedies page"


def test_divisional_charts_keep_the_shape_the_chart_grid_draws(chart):
    for name, varga in chart["divisional_charts"].items():
        assert "lagna" in varga, f"divisional_charts.{name}.lagna is read by ChartGrid"
        assert "planets" in varga, f"divisional_charts.{name}.planets is read by ChartGrid"


def test_other_endpoints_keep_the_fields_their_pages_read():
    """The same contract for every other endpoint a page depends on."""
    cases = [
        ("/api/forecast/monthly", {**BIRTH, "months": 12}, ["areas", "months"]),
        ("/api/forecast/daily", BIRTH, ["panchang", "tara_bala", "chandra_bala"]),
        ("/api/kp/chart", BIRTH, ["cusps", "planets", "significators", "ruling_planets"]),
        ("/api/numerology", {"name": "Contract", "date_of_birth": "2000-02-29"},
         ["name_number", "birth_number", "destiny_number"]),
    ]
    for path, payload, fields in cases:
        response = client.post(path, json=payload)
        assert response.status_code == 200, f"{path} returned {response.status_code}"
        body = response.json()
        for field in fields:
            assert field in body, f"MISSING {path} -> {field!r}, which its page reads"


def test_schema_version_is_declared():
    """A version the frontend could branch on if the contract ever has to break."""
    assert client.post("/api/chart", json=BIRTH).json()["schema_version"]


def test_the_contract_list_is_not_empty():
    """Guards the guard: an emptied list would make every test above pass vacuously."""
    assert len(CHART_CONTRACT) >= 25
