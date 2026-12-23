"""The forecast must be capable of saying no.

A user reported the forecast as "wrong" and they were right: every area of every month
came out positive. Career read "supportive" for twelve months straight. A forecast that
only ever says things are good carries no information at all.

The cause was structural, not a matter of taste. `_transit_component` scored a
favourable gochar at +0.5 and simply ignored an unfavourable one - there was no
negative branch - so the transit term was negative in 9% of months and sat at a median
of +0.8. The dasha term was similarly lopsided at +1.0 against -0.5. Together they put
a permanent positive floor of about +0.57 under every month of every area.

These tests pin the shape of the output rather than any particular number, so the
engine can be retuned but cannot quietly collapse into optimism again.
"""
from __future__ import annotations

import statistics
from collections import Counter
from datetime import date, datetime

import pytest

from backend.engine.chart import build_chart
from backend.forecast.monthly_score import forecast_life_areas
from backend.rules.engine import evaluate_doshas, evaluate_yogas
from backend.rules.readings import all_readings
from backend.rules.synthesis import all_life_areas

CHARTS = [
    ("Barshi 2002", datetime(2002, 1, 26, 5, 0), 18.2341, 75.6875, "Asia/Kolkata"),
    ("Bengaluru 1990", datetime(1990, 8, 21, 5, 58), 12.9716, 77.5946, "Asia/Kolkata"),
    ("Sydney 1978", datetime(1978, 11, 23, 14, 20), -33.8688, 151.2093, "Australia/Sydney"),
    ("Delhi 1985", datetime(1985, 12, 3, 19, 10), 28.6139, 77.2090, "Asia/Kolkata"),
    ("Chennai 2000", datetime(2000, 2, 29, 6, 45), 13.0827, 80.2707, "Asia/Kolkata"),
]


def _full(spec):
    _label, when, lat, lon, tz = spec
    chart = build_chart(name="t", birth_local=when, latitude=lat, longitude=lon, timezone_name=tz)
    chart["yogas"] = evaluate_yogas(chart)
    chart["doshas"] = evaluate_doshas(chart)
    chart["readings"] = all_readings(chart)
    chart["life_areas"] = all_life_areas(chart)
    return chart


FORECASTS = [(spec[0], forecast_life_areas(_full(spec), start=date(2026, 12, 1), months=12))
             for spec in CHARTS]

ALL_SCORES = [m["score"] for _l, f in FORECASTS for months in f["areas"].values() for m in months]
ALL_LABELS = [m["label"] for _l, f in FORECASTS for months in f["areas"].values() for m in months]


def test_the_forecast_is_not_uniformly_positive():
    """The exact failure that was reported."""
    negative = sum(1 for s in ALL_SCORES if s < 0)
    assert negative > 0, "not one month of any area in any chart scored below zero"
    share = negative / len(ALL_SCORES)
    # Thresholds taken from measuring both versions rather than picked by feel: with the
    # lopsided scoring this sat at 12.7%, and with both branches scored it is 37%.
    assert 0.20 < share < 0.75, (
        f"{share:.0%} of months are negative - a forecast should be able to say both "
        f"yes and no, and this is lopsided"
    )


def test_the_median_month_is_near_neutral():
    median = statistics.median(ALL_SCORES)
    # Was +0.43 with the lopsided scoring, +0.17 with it fixed.
    assert -0.35 < median < 0.35, (
        f"median month scores {median:+.2f}; a systematic offset like this means every "
        f"reading is being nudged the same way regardless of the chart"
    )


def test_the_most_negative_label_is_reachable():
    """The sharpest signal of the original bug: across five charts and twelve months of
    eight life areas - 480 readings - the word "challenging" never appeared once. The
    engine had a label it was structurally incapable of producing."""
    counts = Counter(ALL_LABELS)
    assert counts.get("challenging", 0) > 0, (
        f"no month of any area in any chart is ever 'challenging': {dict(counts)}"
    )


def test_more_than_one_label_is_ever_used():
    counts = Counter(ALL_LABELS)
    assert len(counts) >= 3, f"only these labels ever appear: {dict(counts)}"
    for label, count in counts.items():
        assert count / len(ALL_LABELS) < 0.85, f"{label!r} is {count/len(ALL_LABELS):.0%} of all months"


@pytest.mark.parametrize("label,forecast", FORECASTS, ids=[c[0] for c in CHARTS])
def test_each_chart_shows_variation_across_months(label, forecast):
    for area, months in forecast["areas"].items():
        scores = [m["score"] for m in months]
        assert max(scores) - min(scores) > 0.05, (
            f"{label}/{area}: all twelve months score within {max(scores)-min(scores):.3f} "
            f"of each other, so the month is making no difference"
        )


def test_a_weak_natal_area_is_not_dragged_positive_every_month():
    """Natal promise carries the largest weight. An area the chart genuinely does not
    support should be able to show that in at least one month, rather than being lifted
    by the other terms every single time."""
    offenders = []
    for spec in CHARTS:
        chart = _full(spec)
        forecast = forecast_life_areas(chart, start=date(2026, 12, 1), months=12)
        for area, natal in chart["life_areas"].items():
            if natal["strength_score"] >= -0.3:
                continue  # only areas the chart genuinely does not support
            scores = [m["score"] for m in forecast["areas"][area]]
            if min(scores) > 0.3:
                offenders.append(
                    f"{spec[0]}/{area}: natal promise {natal['strength_score']:+.2f} "
                    f"but the worst month is still {min(scores):+.2f}")
    assert not offenders, "weak areas never show it: " + "; ".join(offenders)


def test_transit_scores_both_directions():
    """The specific omission: an unfavourable gochar used to contribute nothing."""
    import inspect
    from backend.forecast import monthly_score
    source = inspect.getsource(monthly_score._transit_component)
    assert "-0.5" in source, "no negative branch for an unfavourable transit"
    assert "difficult house from the Moon" in source
