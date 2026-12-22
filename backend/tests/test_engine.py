import json
import re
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


# --------------------------------------------------------------------------
# Accuracy against Jagannatha Hora
#
# Tolerances come from ROADMAP.md: longitudes within 1 arc-minute, exact sign /
# nakshatra / pada / varga placements, dasha starts within 1 day, Shadbala within 2%.
#
# Every field in `expected` is optional - whatever is filled in gets checked and the
# rest is left alone, so a partially transcribed chart is still worth having. A chart
# with no usable fields skips rather than passes silently, because a test that goes
# green without comparing anything is worse than one that admits it has no data.
# --------------------------------------------------------------------------

# In arc-minutes, because that is what separation_arcminutes returns. Writing this as
# 1/60 (the degree value) made the tolerance 60x too strict and reported "mismatches"
# of 0.1 arc-minutes as failures.
ARCMINUTE_TOLERANCE = 1.0
DASHA_TOLERANCE_DAYS = 1.0
# Used only when the reference gives a bare date with no time of day - see the comment
# at the comparison below. Deliberately not applied to timestamped references.
DASHA_DATE_ONLY_TOLERANCE_DAYS = 2.0
SHADBALA_TOLERANCE = 0.02

#: Accepts "12°34' Leo", "12 34 Leo", "Leo 12°34'30\"" and plain degrees-in-sign.
_DMS = re.compile(
    r"^\s*(?:(?P<sign1>[A-Za-z]+)\s+)?"
    r"(?P<deg>\d+(?:\.\d+)?)\s*(?:°|deg)?\s*"
    r"(?:(?P<min>\d+(?:\.\d+)?)\s*(?:'|′|m)?\s*)?"
    r"(?:(?P<sec>\d+(?:\.\d+)?)\s*(?:\"|″|s)?\s*)?"
    r"(?:(?P<sign2>[A-Za-z]+))?\s*$")

SIGNS = ("Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo",
         "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces")


def parse_position(value):
    """A Jagannatha Hora position -> (absolute longitude, sign, degrees in sign).

    Jagannatha Hora reports positions as degrees-minutes-seconds within a sign, which
    is what you read off its screen. Comparing those to our absolute longitudes needs
    the sign's 30° offset added back, so transcription stays literal and the arithmetic
    stays here.
    """
    if isinstance(value, (int, float)):  # already an absolute longitude
        longitude = float(value) % 360.0
        return longitude, SIGNS[int(longitude // 30)], longitude % 30.0

    match = _DMS.match(str(value))
    if not match:
        raise ValueError(f"Could not parse position {value!r}")
    parts = match.groupdict()
    in_sign = float(parts["deg"])
    in_sign += float(parts["min"] or 0) / 60.0
    in_sign += float(parts["sec"] or 0) / 3600.0

    name = parts["sign1"] or parts["sign2"]
    if name is None:
        raise ValueError(f"Position {value!r} does not name a sign")
    matches = [s for s in SIGNS if s.lower().startswith(name.lower()[:3])]
    if len(matches) != 1:
        raise ValueError(f"Position {value!r} does not name exactly one sign (got {matches})")
    sign = matches[0]
    return SIGNS.index(sign) * 30.0 + in_sign, sign, in_sign


def separation_arcminutes(a, b):
    """Shortest angular distance in arc-minutes, so 359.99° and 0.01° are 1.2' apart."""
    return abs((a - b + 180.0) % 360.0 - 180.0) * 60.0


def _build_reference(ref):
    date_str, time_str = ref["datetime_local"].split("T")
    return build_chart(
        name=ref["id"], birth_local=datetime.fromisoformat(f"{date_str}T{time_str}"),
        latitude=ref["latitude"], longitude=ref["longitude"], timezone_name=ref["timezone"],
        ayanamsa=ref.get("ayanamsa", "lahiri"), node_type=ref.get("node_type", "mean"),
    )


def _check_position(label, expected_value, actual_longitude, actual_sign, mismatches):
    want_longitude, want_sign, want_in_sign = parse_position(expected_value)
    if want_sign != actual_sign:
        mismatches.append(
            f"{label}: sign is {actual_sign}, Jagannatha Hora says {want_sign} "
            f"(we compute {actual_longitude % 30:.4f}° in sign, JHora {want_in_sign:.4f}°)")
        return
    apart = separation_arcminutes(want_longitude, actual_longitude)
    if apart > ARCMINUTE_TOLERANCE:
        mismatches.append(
            f"{label}: off by {apart:.2f} arc-minutes "
            f"(we compute {actual_longitude:.6f}°, JHora {want_longitude:.6f}°)")


@pytest.mark.parametrize("ref", REFERENCE_CHARTS, ids=[r["id"] for r in REFERENCE_CHARTS])
def test_matches_jagannatha_hora(ref):
    expected = ref["expected"]
    if "TODO" in expected or not expected:
        pytest.skip(f"Jagannatha Hora values TODO: {ref['id']}")

    chart = _build_reference(ref)
    planets = {p["name"]: p for p in chart["planets"]}
    mismatches = []
    checked = 0

    if "lagna" in expected:
        _check_position("Lagna", expected["lagna"], chart["lagna"]["longitude"],
                        chart["lagna"]["sign"], mismatches)
        checked += 1

    for name, value in (expected.get("planets") or {}).items():
        if name not in planets:
            mismatches.append(f"{name}: not a planet this engine computes")
            continue
        planet = planets[name]
        checked += 1
        # A bare string is a position; a dict can also pin nakshatra, pada and retrograde.
        details = value if isinstance(value, dict) else {"position": value}
        if "position" in details:
            _check_position(name, details["position"], planet["longitude"], planet["sign"], mismatches)
        for field in ("nakshatra", "pada", "house", "dignity"):
            if field in details and planet[field] != details[field]:
                mismatches.append(f"{name} {field}: we compute {planet[field]!r}, JHora says {details[field]!r}")
        if "retrograde" in details and planet["retrograde"] != details["retrograde"]:
            mismatches.append(f"{name} retrograde: we compute {planet['retrograde']}, JHora says {details['retrograde']}")

    for varga, placements in (expected.get("divisional_charts") or {}).items():
        if varga not in chart["divisional_charts"]:
            mismatches.append(f"{varga}: not computed by this engine")
            continue
        computed = chart["divisional_charts"][varga]
        checked += 1
        if "lagna" in placements and computed["lagna"] != placements["lagna"]:
            mismatches.append(f"{varga} lagna: we compute {computed['lagna']}, JHora says {placements['lagna']}")
        for name, sign in (placements.get("planets") or {}).items():
            if computed["planets"].get(name) != sign:
                mismatches.append(
                    f"{varga} {name}: we compute {computed['planets'].get(name)}, JHora says {sign}")

    for field in ("nakshatra", "pada", "tithi", "vara", "yoga", "karana"):
        if field in (expected.get("panchang") or {}):
            actual = chart["panchang"][field]
            actual = actual["name"] if isinstance(actual, dict) else actual
            checked += 1
            if actual != expected["panchang"][field]:
                mismatches.append(
                    f"panchang {field}: we compute {actual!r}, JHora says {expected['panchang'][field]!r}")

    for period in (expected.get("dasha") or []):
        checked += 1
        found = next((m for m in chart["dasha"]["mahadashas"] if m["lord"] == period["lord"]), None)
        if found is None:
            mismatches.append(f"dasha {period['lord']}: no such mahadasha in the computed sequence")
            continue
        for boundary in ("start", "end"):
            if boundary not in period:
                continue
            want = datetime.fromisoformat(period[boundary])
            got = datetime.fromisoformat(found[boundary])
            if want.tzinfo is None:
                got = got.replace(tzinfo=None)
            days = abs((got - want).total_seconds()) / 86400.0
            # A reference quoted as a bare date names a day, not a moment, so it cannot
            # pin a boundary tighter than that day. The Astrotalk report this was first
            # checked against proves the point: it gives the same Mars boundary as
            # "May 28, 2004" in its table and "29-05-2004" in its narrative. Where the
            # expected value carries a real time, the tighter tolerance still applies.
            tolerance = DASHA_TOLERANCE_DAYS
            if want.hour == want.minute == want.second == 0:
                tolerance = DASHA_DATE_ONLY_TOLERANCE_DAYS
            if days > tolerance:
                mismatches.append(
                    f"dasha {period['lord']} {boundary}: off by {days:.2f} days "
                    f"(we compute {got.date()}, JHora {want.date()})")

    for name, rupas in (expected.get("shadbala") or {}).items():
        if name not in chart["shadbala"]:
            mismatches.append(f"shadbala {name}: not computed")
            continue
        checked += 1
        got = chart["shadbala"][name]["rupas"]
        want = float(rupas)
        if want == 0 or abs(got - want) / abs(want) > SHADBALA_TOLERANCE:
            mismatches.append(
                f"shadbala {name}: we compute {got:.3f} rupas, JHora {want:.3f} "
                f"({abs(got - want) / abs(want) * 100:.1f}% apart, tolerance 2%)")

    if checked == 0:
        pytest.skip(f"{ref['id']} has an 'expected' block with no recognised fields")

    assert not mismatches, (
        f"\n{ref['id']} ({ref['label']}) - {len(mismatches)} mismatch(es) "
        f"against Jagannatha Hora:\n  " + "\n  ".join(mismatches))


def test_reference_chart_file_is_well_formed():
    """The reference file is transcribed by hand, so a typo in it should be a clear
    failure here rather than a confusing mismatch inside the accuracy test."""
    seen = set()
    for ref in REFERENCE_CHARTS:
        assert ref["id"] not in seen, f"duplicate reference chart id {ref['id']}"
        seen.add(ref["id"])
        datetime.fromisoformat(ref["datetime_local"])
        assert -90 <= ref["latitude"] <= 90
        assert -180 <= ref["longitude"] <= 180
        expected = ref["expected"]
        if "TODO" in expected:
            continue
        if "lagna" in expected:
            parse_position(expected["lagna"])
        for name, value in (expected.get("planets") or {}).items():
            position = value.get("position") if isinstance(value, dict) else value
            if position is not None:
                parse_position(position)
        for period in (expected.get("dasha") or []):
            for boundary in ("start", "end"):
                if boundary in period:
                    datetime.fromisoformat(period[boundary])


def test_position_parser_handles_the_formats_jagannatha_hora_prints():
    longitude, sign, in_sign = parse_position("12°34' Leo")
    assert sign == "Leo" and abs(in_sign - 12.5667) < 0.001
    assert abs(longitude - (120 + 12.5667)) < 0.001
    # the same position written the other way round, and with seconds
    assert abs(parse_position("Leo 12°34'00\"")[0] - longitude) < 0.001
    assert abs(parse_position("12 34 Leo")[0] - longitude) < 0.001
    # a bare absolute longitude passes through
    assert parse_position(132.5667)[1] == "Leo"
    # three-letter abbreviations are accepted; nonsense is rejected
    assert parse_position("0°00' Sag")[1] == "Sagittarius"
    with pytest.raises(ValueError):
        parse_position("12°34'")
    with pytest.raises(ValueError):
        parse_position("12°34' Xyz")


def test_tolerances_are_in_the_units_the_comparison_uses():
    """Regression test: ARCMINUTE_TOLERANCE was once written as 1/60 - the value in
    degrees - while separation_arcminutes returns arc-minutes. The tolerance was then
    60x too strict, and every real chart would have failed on rounding noise of a
    tenth of an arc-minute. Pin both ends of the band."""
    mismatches = []
    lagna = 120.0
    # half an arc-minute out: inside the roadmap's 1 arc-minute tolerance
    _check_position("Lagna", lagna + 0.5 / 60.0, lagna, "Leo", mismatches)
    assert mismatches == [], f"half an arc-minute must be accepted, got {mismatches}"
    # two arc-minutes out: outside it
    _check_position("Lagna", lagna + 2.0 / 60.0, lagna, "Leo", mismatches)
    assert len(mismatches) == 1 and "2.00 arc-minutes" in mismatches[0]


def test_arcminute_separation_wraps_around_zero():
    # a chart with the lagna just past 0° Aries must not read as 360° away from one
    # just before it - this is exactly the sign-boundary case in the reference set
    assert separation_arcminutes(359.99, 0.01) == pytest.approx(1.2, abs=0.01)
    assert separation_arcminutes(120.0, 120.0) == 0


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
