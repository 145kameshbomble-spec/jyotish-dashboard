"""Star lord, sub lord and sub-sub lord for any sidereal longitude.

KP subdivides each 13°20' nakshatra among the nine Vimshottari lords in proportion to
their dasha years, starting from the nakshatra's own lord and continuing in dasha
order; each sub is then subdivided again in the same proportion to give the sub-sub.
That makes these three lords pure arithmetic on the longitude - no ephemeris needed
beyond the position itself.
"""
from __future__ import annotations

from backend.engine.core import DASHA_SEQUENCE, DASHA_YEARS, NAKSHATRA_LORDS, NAKSHATRAS, norm360

NAKSHATRA_SPAN = 360.0 / 27.0
TOTAL_DASHA_YEARS = sum(DASHA_YEARS.values())  # 120


def _ordered_from(lord: str) -> list[str]:
    start = DASHA_SEQUENCE.index(lord)
    return [DASHA_SEQUENCE[(start + i) % 9] for i in range(9)]


def _subdivide(start: float, span: float, first_lord: str) -> list[tuple[str, float, float]]:
    """Split `span` degrees from `start` among the nine lords in Vimshottari proportion,
    beginning with `first_lord`. Returns (lord, from, to) segments.

    Boundaries are computed from a running total of dasha *years* rather than by adding
    float widths one after another, so the final boundary lands exactly on start + span
    instead of drifting a few ulps below it.
    """
    segments = []
    elapsed_years = 0
    for lord in _ordered_from(first_lord):
        segment_start = start + span * elapsed_years / TOTAL_DASHA_YEARS
        elapsed_years += DASHA_YEARS[lord]
        segment_end = start + span * elapsed_years / TOTAL_DASHA_YEARS
        segments.append((lord, segment_start, segment_end))
    return segments


def _segment_containing(segments: list[tuple[str, float, float]], position: float) -> tuple[str, float, float]:
    """The segment holding `position`. Selected as the last segment that starts at or
    before the position rather than by a strict start <= p < end test: a position sitting
    exactly on a computed boundary would otherwise match no segment at all."""
    chosen = segments[0]
    for segment in segments:
        if segment[1] <= position:
            chosen = segment
        else:
            break
    return chosen


def lords_for(longitude: float) -> dict:
    """Sign lord, star (nakshatra) lord, sub lord and sub-sub lord for a longitude."""
    from backend.engine.core import SIGN_LORDS, SIGNS, sign_index

    position = norm360(longitude)
    nakshatra_index = int(position // NAKSHATRA_SPAN)
    nakshatra_start = nakshatra_index * NAKSHATRA_SPAN
    star_lord = NAKSHATRA_LORDS[nakshatra_index]

    sub_lord, sub_from, sub_to = _segment_containing(
        _subdivide(nakshatra_start, NAKSHATRA_SPAN, star_lord), position)
    sub_sub_lord = _segment_containing(
        _subdivide(sub_from, sub_to - sub_from, sub_lord), position)[0]

    return {
        "longitude": position,
        "sign": SIGNS[sign_index(position)],
        "sign_lord": SIGN_LORDS[sign_index(position)],
        "nakshatra": NAKSHATRAS[nakshatra_index],
        "star_lord": star_lord,
        "sub_lord": sub_lord,
        "sub_sub_lord": sub_sub_lord,
    }
