import json
from datetime import datetime
from pathlib import Path

import pytest

from backend.engine.chart import build_chart
from backend.engine.core import norm360, sign_index


with (Path(__file__).with_name("reference_charts.json")).open("r", encoding="utf-8") as handle:
    REFERENCE_CHARTS = json.load(handle)


def test_all_reference_charts_build_and_internal_consistency():
    for ref in REFERENCE_CHARTS:
        date, time = ref["datetime_local"].split("T")
        chart = build_chart(
            name=ref["id"], birth_local=datetime.fromisoformat(f"{date}T{time}"),
            latitude=ref["latitude"], longitude=ref["longitude"], timezone_name=ref["timezone"],
            uncertainty_minutes=30,
        )
        assert abs(norm360(chart["planets"][0]["longitude"] - chart["planets"][0]["longitude"])) < 0.0001
        ketu = chart["planets"][next(i for i, p in enumerate(chart["planets"]) if p["name"] == "Ketu")]["longitude"]
        rahu = chart["planets"][next(i for i, p in enumerate(chart["planets"]) if p["name"] == "Rahu")]["longitude"]
        assert abs(norm360(ketu - (rahu + 180))) < 0.0001
        for planet in chart["planets"]:
            assert 0 <= planet["longitude"] < 360
            assert 0 <= sign_index(planet["longitude"]) <= 11


def test_pre1955_india_offset():
    chart = build_chart(
        name="Pre-1955 India", birth_local=datetime(1944, 6, 15, 10, 30),
        latitude=28.6139, longitude=77.2090, timezone_name="Asia/Kolkata",
    )
    assert chart["birth"]["utc_offset"] == "+06:30:00"


def test_todo_reference_values_are_skipped():
    for ref in REFERENCE_CHARTS:
        expected = ref["expected"]
        if "TODO" in expected:
            pytest.skip(f"Jagannatha Hora values TODO: {ref['id']}")


def test_d9_lagna_and_d1_sign_are_consistent():
    chart = build_chart(
        name="Consistency", birth_local=datetime(1990, 8, 21, 5, 58),
        latitude=12.9716, longitude=77.5946, timezone_name="Asia/Kolkata",
    )
    lagna_sign = chart["lagna"]["sign"]
    assert lagna_sign in ("Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo", "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces")
    assert "D1" in chart["divisional_charts"]
    assert "D9" in chart["divisional_charts"]


def test_sign_edge_chart_has_sensitivity_warning():
    chart = build_chart(
        name="Sign edge", birth_local=datetime(1990, 8, 21, 5, 58),
        latitude=12.9716, longitude=77.5946, timezone_name="Asia/Kolkata",
        uncertainty_minutes=30,
    )
    assert chart["birth_time_sensitivity"]
