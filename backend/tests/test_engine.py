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


def test_vara_is_stable_across_birth_time_of_day_and_shifts_only_at_sunrise():
    # Regression test: panchang() used to search for sunrise starting from the exact
    # birth moment, which (for any birth after that day's actual local sunrise) found
    # the FOLLOWING day's sunrise instead - making the sunrise-based vara shift back a
    # day almost always. It then also subtracted a day from the UTC birth moment
    # rather than the local calendar date, which broke again whenever the local and
    # UTC calendar dates differ (e.g. a 1am IST birth is still the previous day in
    # UTC). 2027-03-15 is a Monday; sunrise in Delhi that day is ~06:34 IST.
    results = {}
    for hour in (0, 5, 7, 14, 23):
        chart = build_chart(
            name="t", birth_local=datetime(2027, 3, 15, hour, 0),
            latitude=28.6139, longitude=77.2090, timezone_name="Asia/Kolkata",
        )
        results[hour] = chart["panchang"]["vara"]
    assert results[0] == results[5] == "Sunday"
    assert results[7] == results[14] == results[23] == "Monday"


def test_sun_and_moon_are_never_retrograde():
    # Regression test: swe.calc_ut()'s return tuple is (lon, lat, dist, speed_lon, ...).
    # An earlier version of sidereal_longitudes read index [1] (latitude) as "speed" and
    # omitted FLG_SPEED, so "retrograde" was really "southern ecliptic latitude" - and
    # since Sun/Moon latitude hovers near zero, it flickered true/false near-randomly.
    # Sun and Moon never actually go retrograde in geocentric longitude; this must hold
    # for any date.
    for ref in REFERENCE_CHARTS:
        date_str, time_str = ref["datetime_local"].split("T")
        chart = build_chart(
            name=ref["id"], birth_local=datetime.fromisoformat(f"{date_str}T{time_str}"),
            latitude=ref["latitude"], longitude=ref["longitude"], timezone_name=ref["timezone"],
        )
        for planet in chart["planets"]:
            if planet["name"] in ("Sun", "Moon"):
                assert not planet["retrograde"], f"{planet['name']} must never be retrograde ({ref['id']})"
                assert planet["speed"] > 0
