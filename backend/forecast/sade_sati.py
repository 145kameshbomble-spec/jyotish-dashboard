"""Sade Sati (Saturn transiting the 12th, 1st, or 2nd house from the natal Moon) and
Dhaiya/Kantaka Shani (Saturn transiting the 4th or 8th from the natal Moon), found by
scanning Saturn's actual sign over a lifetime horizon rather than using the common
~2.5-years-per-sign estimate, so phase boundaries line up with Saturn's real (unequal,
retrograde-interrupted) sign durations.

Saturn needs ~2.5 years to cross a sign and never moves more than ~0.14 deg/day, so the
scan steps in `_STEP_DAYS` jumps and only then bisects down to the exact day where the
house changes - a century of day-by-day sampling of all nine grahas (the previous
approach) cost ~1.5s on the main thread and ~15s on the worker thread FastAPI runs sync
endpoints on.
"""
from __future__ import annotations

from datetime import date, timedelta

from backend.engine.core import sign_index

from .daily_positions import single_longitude_on

SADE_SATI_HOUSES = {12: "phase_1_rising", 1: "phase_2_peak", 2: "phase_3_setting"}
DHAIYA_HOUSES = {4: "fourth_house_dhaiya", 8: "eighth_house_dhaiya"}

DEFAULT_HORIZON_YEARS = 100
_STEP_DAYS = 5
_ONE_DAY = timedelta(days=1)


def _house_from_moon(saturn_longitude: float, moon_sign_index: int) -> int:
    return (sign_index(saturn_longitude) - moon_sign_index) % 12 + 1


def _saturn_house_runs(natal_moon_longitude: float, start: date, end: date, ayanamsa: str) -> list[dict]:
    """Contiguous runs of {house, start, end} for Saturn's house from the natal Moon."""
    moon_sign_index = sign_index(natal_moon_longitude)

    def house_on(day: date) -> int:
        return _house_from_moon(single_longitude_on(day, "Saturn", ayanamsa), moon_sign_index)

    runs: list[dict] = []
    run_start = start
    current = house_on(start)
    cursor = start

    while cursor < end:
        probe = min(cursor + timedelta(days=_STEP_DAYS), end)
        if house_on(probe) == current:
            cursor = probe
            continue

        # The house changed somewhere in (cursor, probe]: bisect to the exact first day.
        low, high = cursor, probe
        while (high - low).days > 1:
            middle = low + (high - low) / 2
            if house_on(middle) == current:
                low = middle
            else:
                high = middle

        runs.append({"house": current, "start": run_start.isoformat(), "end": (high - _ONE_DAY).isoformat()})
        run_start = high
        current = house_on(high)
        cursor = high

    runs.append({"house": current, "start": run_start.isoformat(), "end": end.isoformat()})
    return runs


def _periods_for(runs: list[dict], label_by_house: dict[int, str]) -> list[dict]:
    return [
        {"house": run["house"], "label": label_by_house[run["house"]], "start": run["start"], "end": run["end"]}
        for run in runs if run["house"] in label_by_house
    ]


#: A Sade Sati run lasts about 7.5 years, so a scan that starts this far before the
#: period of interest is guaranteed to contain the true start of anything already in
#: progress. Dhaiya runs are shorter and are covered by the same margin.
_RUN_LOOKBACK_YEARS = 10


def compute(natal_moon_longitude: float, birth_date: date, reference_date: date | None = None,
            horizon_years: int = DEFAULT_HORIZON_YEARS, ayanamsa: str = "lahiri", node_type: str = "mean",
            window_start: date | None = None, window_end: date | None = None) -> dict:
    """Saturn's Sade Sati and Dhaiya periods.

    By default this scans the whole life, which is what the Sade Sati page wants - a
    lifetime timeline. A caller that only needs to know whether a *particular* stretch
    is affected should pass `window_start`/`window_end` instead: scanning a century to
    answer a question about twelve months was 58% of the entire monthly forecast, and
    about 7,600 of its ephemeris calls.

    The scan still begins `_RUN_LOOKBACK_YEARS` before the requested window so that a
    period already in progress is reported with its real start date, not the window's.
    """
    reference_date = reference_date or date.today()
    if window_start is not None:
        scan_start = max(birth_date, window_start - timedelta(days=365.25 * _RUN_LOOKBACK_YEARS))
        end = window_end or (window_start + timedelta(days=365.25))
    else:
        scan_start = birth_date
        end = birth_date + timedelta(days=365.25 * horizon_years)
    runs = _saturn_house_runs(natal_moon_longitude, scan_start, end, ayanamsa)

    sade_sati_periods = _periods_for(runs, SADE_SATI_HOUSES)
    dhaiya_periods = _periods_for(runs, DHAIYA_HOUSES)

    def _active(periods):
        for period in periods:
            if period["start"] <= reference_date.isoformat() <= period["end"]:
                return period
        return None

    return {
        "sade_sati_periods": sade_sati_periods,
        "dhaiya_periods": dhaiya_periods,
        "current_sade_sati_phase": _active(sade_sati_periods),
        "current_dhaiya": _active(dhaiya_periods),
        "horizon_years": horizon_years,
    }
