from datetime import date, datetime

import pytest

from backend.engine.chart import build_chart
from backend.matching.ashtakoota import MAX_GUNAS, TOTAL_MAX, ashtakoota
from backend.matching.milan import milan
from backend.numerology.chaldean import (
    CHALDEAN_VALUES, COMPOUND_MEANINGS, birth_number, destiny_number, name_number, report,
)
from backend.rectification.engine import rectify
from backend.rectification.events import EVENT_TYPES
from backend.rules.banned_words import find_banned_words

BRIDE = build_chart(name="Bride", birth_local=datetime(1992, 5, 14, 9, 20), latitude=19.0760, longitude=72.8777, timezone_name="Asia/Kolkata")
GROOM = build_chart(name="Groom", birth_local=datetime(1990, 8, 21, 5, 58), latitude=12.9716, longitude=77.5946, timezone_name="Asia/Kolkata")

LIFE_EVENTS = [
    {"type": "marriage", "date": "2016-11-24"},
    {"type": "first_job", "date": "2012-07-02"},
    {"type": "childbirth", "date": "2019-03-15"},
    {"type": "relocation", "date": "2014-01-20"},
    {"type": "education_milestone", "date": "2010-06-10"},
]


# --- Numerology ---

def test_chaldean_table_has_no_nine_and_covers_every_letter():
    assert set(CHALDEAN_VALUES.values()) == {1, 2, 3, 4, 5, 6, 7, 8}, "Chaldean assigns no letter the value 9"
    assert len(CHALDEAN_VALUES) == 26


def test_name_number_is_the_chaldean_sum_reduced():
    # C=3, H=5, E=5, I=1, R=2, O=7 -> 23 -> 2+3 = 5
    result = name_number("Cheiro")
    assert result["total"] == 23
    assert result["compound_number"] == 23
    assert result["single_digit"] == 5
    assert result["letters_counted"] == 6


def test_name_number_ignores_non_letters():
    assert name_number("A B-C")["total"] == name_number("ABC")["total"] == 1 + 2 + 3


def test_birth_and_destiny_numbers():
    assert birth_number(date(1988, 5, 18))["single_digit"] == 9  # 18 -> 1+8
    # 1988-05-18 -> 1+9+8+8+0+5+1+8 = 40 -> 4
    destiny = destiny_number(date(1988, 5, 18))
    assert destiny["total"] == 40
    assert destiny["single_digit"] == 4


def test_compound_meanings_are_left_unfilled_rather_than_invented():
    assert set(COMPOUND_MEANINGS.keys()) == set(range(10, 53))
    assert all(v["meaning_en"] is None for v in COMPOUND_MEANINGS.values()), (
        "compound-number readings must come from the source text, not be invented"
    )
    result = report("Cheiro", date(1988, 5, 18))
    assert result["source_status"] == "needs_review"
    assert result["is_jyotish"] is False
    assert result["compound_meanings_filled"] == 0


# --- Ashtakoota / Milan ---

def test_ashtakoota_maxima_sum_to_36():
    assert TOTAL_MAX == 36
    assert MAX_GUNAS == {"varna": 1, "vashya": 2, "tara": 3, "yoni": 4, "graha_maitri": 5, "gana": 6, "bhakoot": 7, "nadi": 8}


def test_ashtakoota_points_never_exceed_their_maxima():
    bride_moon = next(p["longitude"] for p in BRIDE["planets"] if p["name"] == "Moon")
    groom_moon = next(p["longitude"] for p in GROOM["planets"] if p["name"] == "Moon")
    result = ashtakoota(bride_moon, groom_moon)
    for koota in result["kootas"]:
        assert 0 <= koota["points"] <= koota["max_points"], koota["koota"]
    assert 0 <= result["total_points"] <= 36


def test_identical_moons_share_nadi_with_no_exception_available():
    moon = next(p["longitude"] for p in BRIDE["planets"] if p["name"] == "Moon")
    result = ashtakoota(moon, moon)
    by_name = {k["koota"]: k for k in result["kootas"]}
    # Same nakshatra, pada and sign: same nadi scores zero, and neither classical Nadi
    # exception (different pada, or same nakshatra in different rashis) applies.
    assert by_name["nadi"]["points"] == 0
    assert not any(e["rule"].startswith("same_nakshatra") for e in result["exceptions_applied"])
    # Same sign is a 1/1 relationship, so Bhakoot dosha does not arise at all.
    assert by_name["bhakoot"]["points"] == 7
    assert by_name["gana"]["points"] == 6
    assert by_name["yoni"]["points"] == 4
    assert by_name["graha_maitri"]["points"] == 5


def test_bhakoot_dosha_is_cancelled_when_both_moon_signs_share_a_lord():
    # Aries (5 deg) and Scorpio (215 deg) stand 6/8 from each other - the classical
    # Bhakoot zero - but both are ruled by Mars, which classically waives it.
    result = ashtakoota(5.0, 215.0)
    by_name = {k["koota"]: k for k in result["kootas"]}
    assert by_name["bhakoot"]["points"] == 0
    assert any(e["rule"] == "same_moon_sign_lord" for e in result["exceptions_applied"])


def test_simplified_kootas_are_declared():
    bride_moon = next(p["longitude"] for p in BRIDE["planets"] if p["name"] == "Moon")
    groom_moon = next(p["longitude"] for p in GROOM["planets"] if p["name"] == "Moon")
    result = ashtakoota(bride_moon, groom_moon)
    assert set(result["simplified_kootas"]) == {"vashya", "yoni"}, (
        "the two kootas whose full classical matrix is not reproduced must say so"
    )


def test_milan_output_is_calm_and_never_advises_against_marriage():
    result = milan(BRIDE, GROOM)
    texts = [result["summary_en"], result["disclaimer_en"], result["manglik"]["summary_en"]]
    texts += result["beyond_gunas"]["supporting_factors_en"]
    texts += result["beyond_gunas"]["areas_to_work_on_en"]

    offenders = {t: find_banned_words(t) for t in texts if find_banned_words(t)}
    assert offenders == {}
    joined = " ".join(texts).lower()
    for forbidden in ("do not marry", "should not marry", "avoid this marriage", "incompatible"):
        assert forbidden not in joined


def test_milan_manglik_uses_post_cancellation_status():
    result = milan(BRIDE, GROOM)
    for side in ("bride", "groom"):
        assert result["manglik"][side]["status"] in ("present", "cancelled", "absent")


# --- Rectification ---

def test_rectification_ranks_distinct_candidates_with_time_ranges():
    result = rectify(date(1988, 5, 18), "10:00", "11:00", 27.7172, 85.3240, "Asia/Kathmandu", LIFE_EVENTS)
    assert result["window"]["candidates_evaluated"] == 61
    assert 1 <= len(result["top_candidates"]) <= 3
    signatures = {
        (c["lagna_sign"], c["d9_lagna"], c["d10_lagna"], c["moon_nakshatra"], c["first_mahadasha_lord"])
        for c in result["top_candidates"]
    }
    assert len(signatures) == len(result["top_candidates"]), "candidates must be distinct charts"
    for candidate in result["top_candidates"]:
        assert candidate["time_range"]["from"] <= candidate["time_range"]["to"]
        assert candidate["time_range"]["minutes"] >= 1
    scores = [c["score"] for c in result["top_candidates"]]
    assert scores == sorted(scores, reverse=True)


def test_rectification_reports_which_readings_differ():
    result = rectify(date(1988, 5, 18), "10:00", "11:00", 27.7172, 85.3240, "Asia/Kathmandu", LIFE_EVENTS)
    fields = {d["field"] for d in result["readings_that_differ"]}
    assert fields == {"lagna_sign", "d9_lagna", "d10_lagna", "moon_nakshatra", "first_mahadasha_lord"}
    for entry in result["readings_that_differ"]:
        assert entry["differs"] == (len(set(entry["values"].values())) > 1)


def test_rectification_confidence_is_honest_when_nothing_separates():
    # A one-minute window cannot distinguish anything: confidence must say so rather
    # than presenting the single candidate as a finding.
    result = rectify(date(1988, 5, 18), "10:00", "10:00", 27.7172, 85.3240, "Asia/Kathmandu", LIFE_EVENTS)
    assert result["confidence"]["level"] == "none"
    assert result["confidence"]["score_spread"] == 0


def test_rectification_requires_events_and_validates_types():
    with pytest.raises(ValueError):
        rectify(date(1988, 5, 18), "10:00", "11:00", 27.7172, 85.3240, "Asia/Kathmandu", [])
    with pytest.raises(ValueError):
        rectify(date(1988, 5, 18), "10:00", "11:00", 27.7172, 85.3240, "Asia/Kathmandu",
                [{"type": "not_a_real_event", "date": "2016-11-24"}])
    with pytest.raises(ValueError):
        rectify(date(1988, 5, 18), "11:00", "10:00", 27.7172, 85.3240, "Asia/Kathmandu", LIFE_EVENTS)


def test_rectification_never_returns_a_single_overwriting_answer():
    result = rectify(date(1988, 5, 18), "10:00", "11:00", 27.7172, 85.3240, "Asia/Kathmandu", LIFE_EVENTS)
    assert "note_en" in result and "decide yourself" in result["note_en"]
    assert "corrected_time" not in result and "birth_time" not in result


def test_every_event_type_is_usable():
    for event_type in EVENT_TYPES:
        result = rectify(date(1988, 5, 18), "10:00", "10:20", 27.7172, 85.3240, "Asia/Kathmandu",
                         [{"type": event_type, "date": "2015-06-15"}])
        assert result["top_candidates"]
