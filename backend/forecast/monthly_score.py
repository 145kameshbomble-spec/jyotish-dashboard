"""Monthly scoring engine: combines Phase 2's natal life-area strength, the active
dasha/antardasha lords' relation to each area, this month's transits (gochar +
Ashtakavarga transit bindus + Jupiter-Saturn double transit), and Sade Sati/Dhaiya,
into one score per area per month - rather than listing these factors separately.
"""
from __future__ import annotations

from datetime import date, datetime, timedelta

from backend.rules.facts import build_facts
from backend.rules.synthesis import AREA_CONFIG, all_life_areas

from .ashtakavarga_transit import transit_strength
from .daily_positions import positions_on
from .events import all_events
from .gochar import gochar_from_moon
from .jupiter_saturn_double_transit import compute as double_transit_compute
from .sade_sati import compute as sade_sati_compute
from .weights import DHAIYA_PENALTY, LABEL_THRESHOLDS, SADE_SATI_PHASE_PENALTY, WEIGHTS

DUSTHANA_HOUSES = (6, 8, 12)


def _month_bounds(year: int, month: int) -> tuple[date, date]:
    start = date(year, month, 1)
    end = date(year + 1, 1, 1) - timedelta(days=1) if month == 12 else date(year, month + 1, 1) - timedelta(days=1)
    return start, end


def _month_key(d: date) -> str:
    return f"{d.year:04d}-{d.month:02d}"


def _next_n_months(start: date, n: int) -> list[tuple[int, int]]:
    months = []
    year, month = start.year, start.month
    for _ in range(n):
        months.append((year, month))
        month += 1
        if month > 12:
            month, year = 1, year + 1
    return months


def _moon_index(chart: dict) -> int:
    return next(i for i, p in enumerate(chart["planets"]) if p["name"] == "Moon")


def _active_dasha_lords(chart: dict, on_date: date) -> tuple[str | None, str | None]:
    moment = datetime(on_date.year, on_date.month, on_date.day, 12, 0)
    for maha in chart["dasha"]["mahadashas"]:
        maha_start = datetime.fromisoformat(maha["start"]).replace(tzinfo=None)
        maha_end = datetime.fromisoformat(maha["end"]).replace(tzinfo=None)
        if maha_start <= moment <= maha_end:
            for antar in maha["antardashas"]:
                antar_start = datetime.fromisoformat(antar["start"]).replace(tzinfo=None)
                antar_end = datetime.fromisoformat(antar["end"]).replace(tzinfo=None)
                if antar_start <= moment <= antar_end:
                    return maha["lord"], antar["lord"]
            return maha["lord"], None
    return None, None


def _dasha_component(facts: dict, config: dict, maha_lord: str | None, antar_lord: str | None) -> tuple[float, list[tuple[float, str]]]:
    """Returns (score, [(delta, reason_text), ...])."""
    relevant = set(config["karakas"]) | {facts["house_lord"][h] for h in config["houses"]}
    dusthana_lords = {facts["house_lord"][h] for h in DUSTHANA_HOUSES}
    contributions: list[tuple[float, str]] = []
    for role, lord in (("Mahadasha", maha_lord), ("Antardasha", antar_lord)):
        if lord is None:
            continue
        if lord in relevant:
            contributions.append((1.0, f"{role} lord {lord} relates directly to this area"))
        elif lord in dusthana_lords:
            contributions.append((-0.5, f"{role} lord {lord} is a dusthana lord for this chart"))
    score = max(-2.0, min(2.0, sum(delta for delta, _ in contributions)))
    return score, contributions


def _transit_component(chart: dict, facts: dict, config: dict, positions: dict, double_transit_houses: set[int]) -> tuple[float, list[tuple[float, str]]]:
    """Returns (score, [(delta, reason_text), ...])."""
    gochar = gochar_from_moon(positions, chart["planets"][_moon_index(chart)]["longitude"])
    transit_bindus = transit_strength(chart["ashtakavarga"], positions)
    relevant = sorted(set(config["karakas"]) | {facts["house_lord"][h] for h in config["houses"]})

    contributions: list[tuple[float, str]] = []
    for planet in relevant:
        if planet not in gochar:
            continue
        if gochar[planet]["net_favourable"]:
            contributions.append((0.5, f"{planet} transits a favourable house from the Moon"))
        elif gochar[planet]["favourable"] and gochar[planet]["vedha_active"]:
            contributions.append((0.0, f"{planet}'s favourable transit is Vedha-obstructed this month"))
        bindus = transit_bindus.get(planet, {}).get("bav_bindus")
        if bindus is not None:
            if bindus >= 5:
                contributions.append((0.3, f"{planet} transits a sign with {bindus} Ashtakavarga bindus"))
            elif bindus <= 2:
                contributions.append((-0.3, f"{planet} transits a sign with only {bindus} Ashtakavarga bindus"))

    if double_transit_houses & set(config["houses"]):
        contributions.append((0.6, "Jupiter and Saturn are in double transit on this area's house"))

    score = max(-2.0, min(2.0, sum(delta for delta, _ in contributions)))
    return score, contributions


def _sade_sati_component(sade_sati_result: dict, on_date: date) -> tuple[float, list[tuple[float, str]]]:
    iso = on_date.isoformat()
    for period in sade_sati_result["sade_sati_periods"]:
        if period["start"] <= iso <= period["end"]:
            penalty = SADE_SATI_PHASE_PENALTY[period["label"]]
            return penalty, [(penalty, f"Sade Sati {period['label'].replace('_', ' ')} is active")]
    for period in sade_sati_result["dhaiya_periods"]:
        if period["start"] <= iso <= period["end"]:
            return DHAIYA_PENALTY, [(DHAIYA_PENALTY, f"{period['label'].replace('_', ' ')} is active")]
    return 0.0, []


def _label(score: float, components: dict[str, float]) -> str:
    """Per the roadmap: only state a strong (supportive/challenging) prediction when
    at least two of {natal_promise, dasha, transit} agree in sign with the overall
    score; otherwise soften to "mixed"."""
    agreeing = sum(
        1 for key in ("natal_promise", "dasha", "transit")
        if (components[key] > 0 and score > 0) or (components[key] < 0 and score < 0)
    )
    if abs(score) < 0.15:
        return "neutral"
    if score >= LABEL_THRESHOLDS["supportive"] and agreeing >= 2:
        return "supportive"
    if score <= LABEL_THRESHOLDS["challenging"] and agreeing >= 2:
        return "challenging"
    return "mixed"


def forecast_life_areas(chart: dict, start: date | None = None, months: int = 24) -> dict:
    start = start or date.today().replace(day=1)
    facts = build_facts(chart)
    natal_areas = all_life_areas(chart)

    range_end = _month_bounds(*_next_n_months(start, months)[-1])[1]
    events = all_events(start, range_end, chart=chart)
    double_transits = double_transit_compute(chart["lagna"]["longitude"], start, range_end)
    sade_sati_result = sade_sati_compute(
        chart["planets"][_moon_index(chart)]["longitude"],
        datetime.fromisoformat(chart["birth"]["datetime_utc"]).date(),
        reference_date=start,
    )

    month_list = []
    areas_out: dict[str, list[dict]] = {area: [] for area in AREA_CONFIG}

    for year, month in _next_n_months(start, months):
        month_start, month_end = _month_bounds(year, month)
        key = _month_key(month_start)
        mid_month = month_start + (month_end - month_start) // 2
        positions = positions_on(mid_month)

        month_events = [
            e for e in events["sign_ingresses"] + events["stations"] + events["nakshatra_changes"] + events["dasha_changes"]
            if month_start.isoformat() <= e["date"] <= month_end.isoformat()
        ]
        active_double_transit_houses = {
            e["house"] for e in double_transits
            if e["start"] <= month_end.isoformat() and e["end"] >= month_start.isoformat()
        }
        maha_lord, antar_lord = _active_dasha_lords(chart, mid_month)
        sadesati_score, sadesati_contributions = _sade_sati_component(sade_sati_result, mid_month)

        month_list.append({"month": key, "start": month_start.isoformat(), "end": month_end.isoformat(), "key_dates": month_events})

        for area, config in AREA_CONFIG.items():
            natal_score = natal_areas[area]["strength_score"]
            dasha_score, dasha_contributions = _dasha_component(facts, config, maha_lord, antar_lord)
            transit_score, transit_contributions = _transit_component(chart, facts, config, positions, active_double_transit_houses)

            components = {"natal_promise": natal_score, "dasha": dasha_score, "transit": transit_score, "sade_sati": sadesati_score}
            raw = sum(WEIGHTS[k] * components[k] for k in WEIGHTS)
            score = max(-2.0, min(2.0, raw))
            label = _label(score, components)

            weighted_contributions = (
                [(WEIGHTS["natal_promise"] * natal_score, f"Natal promise: {natal_areas[area]['strength_rating']} life area ({natal_score:+.2f})")]
                + [(WEIGHTS["dasha"] * delta, text) for delta, text in dasha_contributions]
                + [(WEIGHTS["transit"] * delta, text) for delta, text in transit_contributions]
                + [(WEIGHTS["sade_sati"] * delta, text) for delta, text in sadesati_contributions]
            )
            top_reasons = [text for _, text in sorted(weighted_contributions, key=lambda item: abs(item[0]), reverse=True)[:3]]

            areas_out[area].append({
                "month": key, "score": round(score, 2), "label": label,
                "reasons": top_reasons, "key_dates": month_events,
            })

    return {"weights": WEIGHTS, "months": month_list, "areas": areas_out}
