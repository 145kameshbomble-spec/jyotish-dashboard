from datetime import date, datetime

from backend.engine.chart import build_chart
from backend.forecast.ashtakavarga_transit import transit_strength
from backend.forecast.daily import daily_report
from backend.forecast.daily_positions import positions_on
from backend.forecast.events import all_events, nakshatra_changes, sign_ingresses, stations
from backend.forecast.gochar import gochar_from_moon
from backend.forecast.jupiter_saturn_double_transit import compute as double_transit_compute
from backend.forecast.monthly_score import _label, forecast_life_areas
from backend.forecast.sade_sati import compute as sade_sati_compute
from backend.rules.banned_words import find_banned_words

CHART_A = build_chart(
    name="A", birth_local=datetime(1990, 8, 21, 5, 58), latitude=12.9716, longitude=77.5946,
    timezone_name="Asia/Kolkata", uncertainty_minutes=15,
)
CHART_B = build_chart(
    name="B", birth_local=datetime(2000, 2, 29, 6, 45), latitude=13.0827, longitude=80.2707,
    timezone_name="Asia/Kolkata", uncertainty_minutes=15,
)


def test_sign_ingresses_detect_a_known_transition_direction():
    events = sign_ingresses(date(2027, 1, 1), date(2027, 2, 28))
    assert all(e["from_sign"] != e["to_sign"] for e in events)
    assert all("planet" in e and "date" in e for e in events)


def test_stations_never_include_sun_moon_rahu_ketu():
    events = stations(date(2020, 1, 1), date(2029, 12, 31))
    planets_seen = {e["planet"] for e in events}
    assert planets_seen.isdisjoint({"Sun", "Moon", "Rahu", "Ketu"})


def test_nakshatra_changes_only_for_slow_grahas():
    events = nakshatra_changes(date(2025, 1, 1), date(2028, 12, 31))
    planets_seen = {e["planet"] for e in events}
    assert planets_seen <= {"Jupiter", "Saturn", "Rahu", "Ketu"}


def test_all_events_excludes_moon_ingresses_but_keeps_dasha_changes():
    events = all_events(date(2027, 1, 1), date(2027, 12, 31), chart=CHART_A)
    assert all(e["planet"] != "Moon" for e in events["sign_ingresses"])
    assert "dasha_changes" in events
    assert all(e["type"] in ("mahadasha_change", "antardasha_change") for e in events["dasha_changes"])


def test_gochar_structure_and_vedha_only_cancels_a_favourable_house():
    positions = positions_on(date(2027, 6, 15))
    report = gochar_from_moon(positions, CHART_A["planets"][_idx(CHART_A, "Moon")]["longitude"])
    for planet, entry in report.items():
        assert set(entry.keys()) == {"house", "favourable", "vedha_active", "vedha_detail", "net_favourable"}
        if entry["vedha_active"]:
            assert entry["favourable"], "Vedha should only ever be evaluated for a favourable house"
        assert entry["net_favourable"] == (entry["favourable"] and not entry["vedha_active"])


def test_ashtakavarga_transit_strength_bindus_within_natal_range():
    positions = positions_on(date(2027, 6, 15))
    report = transit_strength(CHART_A["ashtakavarga"], positions)
    for planet, entry in report.items():
        assert 0 <= entry["bav_bindus"] <= 8
        assert 0 <= entry["sav_bindus"] <= 56


def test_sade_sati_periods_are_non_overlapping_and_sorted():
    moon_index = _idx(CHART_A, "Moon")
    result = sade_sati_compute(
        CHART_A["planets"][moon_index]["longitude"],
        datetime.fromisoformat(CHART_A["birth"]["datetime_utc"]).date(),
        reference_date=date(2010, 1, 1), horizon_years=40,
    )
    periods = result["sade_sati_periods"]
    for a, b in zip(periods, periods[1:]):
        assert a["end"] <= b["start"]
    assert all(p["house"] in (12, 1, 2) for p in periods)
    assert all(p["house"] in (4, 8) for p in result["dhaiya_periods"])


def test_sade_sati_coarse_scan_matches_a_brute_force_daily_scan():
    # The scan steps 5 days at a time and bisects to the exact transition day, because
    # sampling every day (and every graha) cost ~15s on the worker thread FastAPI runs
    # sync endpoints on. Saturn never moves more than ~0.14 deg/day, so it cannot skip
    # a sign inside one step - this test pins that assumption to actual ephemeris data.
    from datetime import timedelta

    from backend.engine.core import sign_index
    from backend.forecast.daily_positions import single_longitude_on
    from backend.forecast.sade_sati import DHAIYA_HOUSES, SADE_SATI_HOUSES

    moon_longitude = CHART_A["planets"][_idx(CHART_A, "Moon")]["longitude"]
    moon_sign_index = sign_index(moon_longitude)
    start = date(1995, 1, 1)
    end = date(2015, 1, 1)

    brute: list[tuple[int, str, str]] = []
    current_house, run_start, day = None, None, start
    while day <= end:
        house = (sign_index(single_longitude_on(day, "Saturn")) - moon_sign_index) % 12 + 1
        if house != current_house:
            if current_house is not None:
                brute.append((current_house, run_start.isoformat(), (day - timedelta(days=1)).isoformat()))
            current_house, run_start = house, day
        day += timedelta(days=1)
    brute.append((current_house, run_start.isoformat(), end.isoformat()))

    result = sade_sati_compute(moon_longitude, start, reference_date=start, horizon_years=20)

    assert [(p["house"], p["start"], p["end"]) for p in result["sade_sati_periods"]] == [
        r for r in brute if r[0] in SADE_SATI_HOUSES
    ]
    assert [(p["house"], p["start"], p["end"]) for p in result["dhaiya_periods"]] == [
        r for r in brute if r[0] in DHAIYA_HOUSES
    ]


def test_double_transit_houses_are_in_valid_range():
    events = double_transit_compute(CHART_A["lagna"]["longitude"], date(2025, 1, 1), date(2027, 12, 31))
    assert all(1 <= e["house"] <= 12 for e in events)
    assert all(e["start"] <= e["end"] for e in events)


def test_monthly_forecast_covers_all_areas_and_months():
    result = forecast_life_areas(CHART_A, start=date(2027, 1, 1), months=12)
    assert len(result["months"]) == 12
    from backend.rules.synthesis import AREA_CONFIG
    assert set(result["areas"].keys()) == set(AREA_CONFIG.keys())
    for area_months in result["areas"].values():
        assert len(area_months) == 12
        for entry in area_months:
            assert -2.0 <= entry["score"] <= 2.0
            assert entry["label"] in ("supportive", "mixed", "challenging", "neutral")
            assert len(entry["reasons_en"]) <= 3
            assert len(entry["reasons_hi"]) == len(entry["reasons_en"])


def test_two_of_three_agreement_rule_softens_the_label():
    # Direct unit test of the labelling rule itself (roadmap: "only state a strong
    # prediction when at least two of {natal, dasha, transit} agree; otherwise use
    # softer wording"), independent of any particular chart's incidental data.
    strong_positive_but_only_one_agrees = {"natal_promise": 1.5, "dasha": -0.3, "transit": -0.2, "sade_sati": 0.0}
    # weighted sum is still >= the supportive threshold, but only natal agrees in sign
    score = sum(w * strong_positive_but_only_one_agrees[k] for w, k in [(0.35, "natal_promise"), (0.25, "dasha"), (0.30, "transit"), (0.10, "sade_sati")])
    assert score >= 0.0  # sanity: not trivially negative
    label = _label(score, strong_positive_but_only_one_agrees)
    assert label == "mixed"

    all_three_agree = {"natal_promise": 1.0, "dasha": 1.0, "transit": 1.0, "sade_sati": 0.0}
    score_agree = sum(w * all_three_agree[k] for w, k in [(0.35, "natal_promise"), (0.25, "dasha"), (0.30, "transit"), (0.10, "sade_sati")])
    assert _label(score_agree, all_three_agree) == "supportive"


def test_daily_report_structure_and_tara_chandra_bala_ranges():
    moon_index = _idx(CHART_A, "Moon")
    report = daily_report(date(2027, 3, 15), 28.6139, 77.2090, CHART_A["planets"][moon_index]["longitude"])
    assert report["panchang"]["vara"] in (
        "Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday",
    )
    assert 1 <= report["tara_bala"]["count_from_natal_nakshatra"] <= 27
    assert report["tara_bala"]["quality"] in ("good", "caution", "avoid")
    assert 1 <= report["chandra_bala"]["house_from_natal_moon"] <= 12
    assert report["chandra_bala"]["quality"] in ("good", "caution")
    for key in ("rahu_kaal", "yamaganda", "gulika_kaal", "abhijit_muhurta"):
        assert "start_utc" in report["day_quality_periods"][key]


def test_no_banned_fear_words_in_forecast_text():
    result = forecast_life_areas(CHART_A, start=date(2027, 1, 1), months=3)
    texts = []
    for area_months in result["areas"].values():
        for entry in area_months:
            texts.extend(entry["reasons_en"])
    offenders = {t: find_banned_words(t) for t in texts if find_banned_words(t)}
    assert offenders == {}


def _idx(chart: dict, name: str) -> int:
    return next(i for i, p in enumerate(chart["planets"]) if p["name"] == name)
