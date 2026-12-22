"""The windowed Sade Sati scan must answer exactly as the lifetime scan does.

The monthly forecast only needs to know whether the months it is forecasting fall in a
Sade Sati or Dhaiya period, but it was scanning a century from birth to find out -
58% of the forecast's total time and some 7,600 ephemeris calls. It now scans only the
window (plus a lookback long enough to contain a period already in progress).

That is an optimisation of a real calculation, so it has to produce the same answers.
These tests check that across charts chosen to put Saturn in every position relative to
the natal Moon, and across dates spanning decades.
"""
from __future__ import annotations

from datetime import date, datetime, timedelta

import pytest

from backend.engine.chart import build_chart
from backend.forecast.sade_sati import compute

# Moon in a spread of signs, so Saturn's relationship to it differs in each chart.
CHARTS = [
    ("Barshi 2002", datetime(2002, 1, 26, 5, 0), 18.2341, 75.6875, "Asia/Kolkata"),
    ("Bengaluru 1990", datetime(1990, 8, 21, 5, 58), 12.9716, 77.5946, "Asia/Kolkata"),
    ("Delhi 1985", datetime(1985, 12, 3, 19, 10), 28.6139, 77.2090, "Asia/Kolkata"),
    ("Sydney 1978", datetime(1978, 11, 23, 14, 20), -33.8688, 151.2093, "Australia/Sydney"),
    ("Chennai 2000", datetime(2000, 2, 29, 6, 45), 13.0827, 80.2707, "Asia/Kolkata"),
]


def _moon_and_birth(spec):
    _label, when, lat, lon, tz = spec
    chart = build_chart(name="t", birth_local=when, latitude=lat, longitude=lon, timezone_name=tz)
    moon = next(p["longitude"] for p in chart["planets"] if p["name"] == "Moon")
    return moon, datetime.fromisoformat(chart["birth"]["datetime_utc"]).date()


CASES = [(spec[0], *_moon_and_birth(spec)) for spec in CHARTS]


def _active_labels(result):
    return ((result["current_sade_sati_phase"] or {}).get("label"),
            (result["current_dhaiya"] or {}).get("label"))


@pytest.mark.parametrize("label,moon,birth", CASES, ids=[c[0] for c in CASES])
@pytest.mark.parametrize("year", [2005, 2012, 2019, 2026, 2033, 2040])
def test_windowed_scan_agrees_with_the_lifetime_scan(label, moon, birth, year):
    reference = date(year, 6, 15)
    if reference < birth:
        pytest.skip("before birth")
    lifetime = compute(moon, birth, reference_date=reference)
    windowed = compute(moon, birth, reference_date=reference,
                       window_start=reference, window_end=reference + timedelta(days=400))
    assert _active_labels(windowed) == _active_labels(lifetime), (
        f"{label} {year}: windowed says {_active_labels(windowed)}, "
        f"lifetime says {_active_labels(lifetime)}")


@pytest.mark.parametrize("label,moon,birth", CASES, ids=[c[0] for c in CASES])
def test_an_in_progress_period_keeps_its_real_start_date(label, moon, birth):
    """The lookback exists so a period already running is reported from its true start,
    not from the edge of the window."""
    for year in range(2004, 2045, 3):
        reference = date(year, 3, 1)
        if reference < birth:
            continue
        lifetime = compute(moon, birth, reference_date=reference)
        windowed = compute(moon, birth, reference_date=reference,
                           window_start=reference, window_end=reference + timedelta(days=400))
        for key in ("current_sade_sati_phase", "current_dhaiya"):
            if lifetime[key] is None:
                assert windowed[key] is None, f"{label} {year} {key}: windowed found a period lifetime did not"
            else:
                assert windowed[key] is not None, f"{label} {year} {key}: windowed missed an active period"
                assert windowed[key]["start"] == lifetime[key]["start"], (
                    f"{label} {year} {key}: windowed start {windowed[key]['start']} "
                    f"!= lifetime {lifetime[key]['start']}")
                assert windowed[key]["house"] == lifetime[key]["house"]


def test_at_least_one_case_actually_has_an_active_period():
    """Guards the guard: if none of these charts were ever in Sade Sati, every
    comparison above would be comparing None with None."""
    found = 0
    for _label, moon, birth in CASES:
        for year in range(2004, 2045, 2):
            result = compute(moon, birth, reference_date=date(year, 6, 1))
            if result["current_sade_sati_phase"] or result["current_dhaiya"]:
                found += 1
    assert found > 20, f"only {found} active periods across all charts and years"


def test_the_lifetime_scan_is_unchanged_for_the_sade_sati_page():
    """The page wants a whole-life timeline; windowing must not have altered it."""
    _label, moon, birth = CASES[0]
    result = compute(moon, birth, reference_date=date(2026, 12, 1))
    assert result["horizon_years"] >= 100
    assert len(result["sade_sati_periods"]) >= 3, "a century should contain several Sade Satis"
