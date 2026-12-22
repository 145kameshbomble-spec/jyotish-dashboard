"""The plain-language layer: the one part written for someone with no vocabulary."""
from __future__ import annotations

from datetime import datetime

import pytest

from backend.engine.chart import build_chart
from backend.rules.banned_words import find_fear_language
from backend.rules.engine import evaluate_doshas, evaluate_yogas
from backend.rules.plain_summary import (
    NAKSHATRA_HI, SIGN_HI, current_mahadasha, plain_summary, tropical_sun_sign,
)
from backend.rules.readings import all_readings
from backend.rules.synthesis import all_life_areas

CHARTS = [
    ("Kamesh", datetime(2002, 1, 26, 5, 5), 21.1458, 79.0882, "Asia/Kolkata"),
    ("A", datetime(1990, 8, 21, 5, 58), 12.9716, 77.5946, "Asia/Kolkata"),
    ("Sydney", datetime(1978, 11, 23, 14, 20), -33.8688, 151.2093, "Australia/Sydney"),
]


def _chart(name, when, lat, lon, tz):
    c = build_chart(name=name, birth_local=when, latitude=lat, longitude=lon, timezone_name=tz)
    c["yogas"] = evaluate_yogas(c)
    c["doshas"] = evaluate_doshas(c)
    c["readings"] = all_readings(c)
    c["life_areas"] = all_life_areas(c)
    return c


CHART_OBJECTS = [_chart(*spec) for spec in CHARTS]


@pytest.mark.parametrize("chart", CHART_OBJECTS, ids=[c[0] for c in CHARTS])
def test_summary_is_bilingual_and_substantial(chart):
    s = plain_summary(chart)
    assert len(s["paragraphs_en"]) >= 3
    assert len(s["paragraphs_en"]) == len(s["paragraphs_hi"])
    for para in s["paragraphs_en"]:
        assert len(para) > 60
    for para in s["paragraphs_hi"]:
        assert any("ऀ" <= ch <= "ॿ" for ch in para), "Hindi paragraph is not Devanagari"


@pytest.mark.parametrize("chart", CHART_OBJECTS, ids=[c[0] for c in CHARTS])
def test_summary_carries_no_fear_language(chart):
    s = plain_summary(chart)
    for para in s["paragraphs_en"] + s["paragraphs_hi"]:
        assert find_fear_language(para) == []


def test_the_star_sign_confusion_is_explained():
    """The case that prompted this: born 26 January, told their rashi was Kumbh
    (Aquarius - the Western Sun sign), while the chart correctly shows a Gemini Moon."""
    chart = CHART_OBJECTS[0]
    s = plain_summary(chart)
    assert s["moon_sign"] == "Gemini"
    assert s["tropical_sun_sign"] == "Aquarius"
    assert "Aquarius" in s["star_sign_note_en"]
    assert SIGN_HI["Aquarius"] in s["star_sign_note_hi"]
    # and it must say neither is wrong, rather than implying the user was mistaken
    assert "neither is a mistake" in s["star_sign_note_en"].lower()


def test_no_star_sign_note_when_the_two_signs_agree():
    for chart in CHART_OBJECTS:
        s = plain_summary(chart)
        if s["tropical_sun_sign"] == s["moon_sign"]:
            assert "star_sign_note_en" not in s


def test_tropical_sun_sign_differs_from_the_sidereal_one_by_an_ayanamsa():
    """Guards against the tropical conversion silently becoming a no-op, which would
    make the note claim the Western sign is the Vedic one."""
    chart = CHART_OBJECTS[0]
    sidereal = next(p["sign"] for p in chart["planets"] if p["name"] == "Sun")
    assert tropical_sun_sign(chart) == "Aquarius"
    assert sidereal == "Capricorn"


def test_hindi_terms_are_translated_not_left_in_english():
    """Regression: the nakshatra name stayed English inside an otherwise Hindi
    sentence, which is exactly the kind of gap the key-parity test cannot see."""
    chart = CHART_OBJECTS[0]
    s = plain_summary(chart)
    hindi = " ".join(s["paragraphs_hi"])
    assert NAKSHATRA_HI[s["nakshatra"]] in hindi
    assert SIGN_HI[s["moon_sign"]] in hindi
    assert s["nakshatra"] not in hindi, "English nakshatra name leaked into the Hindi text"
    assert s["moon_sign"] not in hindi, "English sign name leaked into the Hindi text"


def test_every_sign_and_nakshatra_has_a_hindi_name():
    from backend.engine.core import NAKSHATRAS, SIGNS
    assert set(SIGN_HI) == set(SIGNS)
    assert set(NAKSHATRA_HI) == set(NAKSHATRAS)


def test_summary_is_served_by_the_chart_endpoint():
    from backend.api.main import ChartRequest, _build_full_chart
    result = _build_full_chart(ChartRequest(
        name="K", date_of_birth="2002-01-26", time_of_birth="05:05",
        latitude=21.1458, longitude=79.0882, timezone="Asia/Kolkata"))
    assert result["plain_summary"]["paragraphs_en"]


def test_current_period_is_the_one_running_now_not_the_one_at_birth():
    """Regression test for a visible wrong answer.

    The Overview card said "Current Dasha: Mars until 2004-05-20" for someone born in
    2002 - it was reading mahadashas[0], the period they were *born into*. For anyone
    past infancy that period ended years ago.
    """
    from datetime import datetime, timezone
    from backend.rules.plain_summary import current_mahadasha

    chart = CHART_OBJECTS[0]  # born 2002-01-26
    periods = chart["dasha"]["mahadashas"]
    assert periods[0]["lord"] == "Mars"  # the birth period, which must NOT be reported

    at_2026 = current_mahadasha(chart, datetime(2026, 12, 22, tzinfo=timezone.utc))
    assert at_2026["lord"] == "Jupiter"
    assert at_2026["start"][:4] == "2022" and at_2026["end"][:4] == "2038"

    # it tracks the date rather than being hardcoded
    assert current_mahadasha(chart, datetime(2003, 1, 1, tzinfo=timezone.utc))["lord"] == "Mars"
    assert current_mahadasha(chart, datetime(2010, 1, 1, tzinfo=timezone.utc))["lord"] == "Rahu"
    assert current_mahadasha(chart, datetime(2040, 1, 1, tzinfo=timezone.utc))["lord"] == "Saturn"


def test_current_period_is_within_its_own_dates_for_every_chart():
    from datetime import datetime, timezone
    now = datetime.now(timezone.utc)
    for chart in CHART_OBJECTS:
        period = current_mahadasha(chart, now)
        start = datetime.fromisoformat(period["start"])
        end = datetime.fromisoformat(period["end"])
        assert start <= now < end, f"{period['lord']} does not contain today"


def test_current_period_handles_a_chart_whose_sequence_has_run_out():
    from datetime import datetime, timezone
    chart = CHART_OBJECTS[0]
    far_future = datetime(2500, 1, 1, tzinfo=timezone.utc)
    assert current_mahadasha(chart, far_future) is chart["dasha"]["mahadashas"][-1]
