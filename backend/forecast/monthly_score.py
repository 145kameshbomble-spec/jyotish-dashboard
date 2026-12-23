"""Monthly scoring engine: combines Phase 2's natal life-area strength, the active
dasha/antardasha lords' relation to each area, this month's transits (gochar +
Ashtakavarga transit bindus + Jupiter-Saturn double transit), and Sade Sati/Dhaiya,
into one score per area per month - rather than listing these factors separately.
"""
from __future__ import annotations

from datetime import date, datetime, timedelta

from backend.rules.facts import build_facts
from backend.rules.readings import PLANET_NAME_HI
from backend.rules.synthesis import AREA_CONFIG, all_life_areas

from .ashtakavarga_transit import transit_strength
from .daily_positions import positions_on
from .events import all_events
from .gochar import gochar_from_moon
from .jupiter_saturn_double_transit import compute as double_transit_compute
from .sade_sati import compute as sade_sati_compute
from .weights import DHAIYA_PENALTY, LABEL_THRESHOLDS, SADE_SATI_PHASE_PENALTY, WEIGHTS

DUSTHANA_HOUSES = (6, 8, 12)


def _planet_hi(planet: str) -> str:
    return PLANET_NAME_HI.get(planet, planet)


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


def _dasha_component(facts: dict, config: dict, maha_lord: str | None, antar_lord: str | None) -> tuple[float, list[tuple[float, dict]]]:
    """Returns (score, [(delta, {"en", "hi"}), ...])."""
    relevant = set(config["karakas"]) | {facts["house_lord"][h] for h in config["houses"]}
    dusthana_lords = {facts["house_lord"][h] for h in DUSTHANA_HOUSES}
    contributions: list[tuple[float, dict]] = []
    for role_en, role_hi, lord in (("Mahadasha", "महादशा", maha_lord), ("Antardasha", "अंतर्दशा", antar_lord)):
        if lord is None:
            continue
        if lord in relevant:
            contributions.append((1.0, {
                "en": f"{role_en} lord {lord} relates directly to this area",
                "hi": f"{role_hi} स्वामी {_planet_hi(lord)} का इस क्षेत्र से सीधा संबंध है",
            }))
        elif lord in dusthana_lords:
            # Same magnitude as the positive case. The two were +1.0 and -0.5, which had
            # no stated justification and tilted every dasha period upward.
            contributions.append((-1.0, {
                "en": f"{role_en} lord {lord} is a dusthana lord for this chart",
                "hi": f"{role_hi} स्वामी {_planet_hi(lord)} इस कुंडली में दुस्थान का स्वामी है",
            }))
    score = max(-2.0, min(2.0, sum(delta for delta, _ in contributions)))
    return score, contributions


def _transit_component(chart: dict, facts: dict, config: dict, positions: dict, double_transit_houses: set[int]) -> tuple[float, list[tuple[float, dict]]]:
    """Returns (score, [(delta, {"en", "hi"}), ...])."""
    gochar = gochar_from_moon(positions, chart["planets"][_moon_index(chart)]["longitude"])
    transit_bindus = transit_strength(chart["ashtakavarga"], positions)
    relevant = sorted(set(config["karakas"]) | {facts["house_lord"][h] for h in config["houses"]})

    contributions: list[tuple[float, dict]] = []
    for planet in relevant:
        if planet not in gochar:
            continue
        # Gochar marks a transit favourable or unfavourable, and Vedha can obstruct
        # either. An earlier version scored only the favourable case and silently
        # ignored unfavourable transits, so a planet moving through a difficult house
        # from the Moon counted for nothing. That made the transit component negative
        # in only 9% of months and put a permanent positive floor under every forecast.
        favourable = gochar[planet]["favourable"]
        obstructed = gochar[planet]["vedha_active"]
        if obstructed:
            # Vedha cancels the result in whichever direction it was pointing.
            contributions.append((0.0, {
                "en": f"{planet}'s {'favourable' if favourable else 'difficult'} transit is Vedha-obstructed this month",
                "hi": f"{_planet_hi(planet)} का {'अनुकूल' if favourable else 'प्रतिकूल'} गोचर इस माह वेध से बाधित है",
            }))
        elif favourable:
            contributions.append((0.5, {
                "en": f"{planet} transits a favourable house from the Moon",
                "hi": f"{_planet_hi(planet)} चंद्रमा से अनुकूल भाव में गोचर कर रहा है",
            }))
        else:
            contributions.append((-0.5, {
                "en": f"{planet} transits a difficult house from the Moon",
                "hi": f"{_planet_hi(planet)} चंद्रमा से प्रतिकूल भाव में गोचर कर रहा है",
            }))
        bindus = transit_bindus.get(planet, {}).get("bav_bindus")
        if bindus is not None:
            if bindus >= 5:
                contributions.append((0.3, {
                    "en": f"{planet} transits a sign with {bindus} Ashtakavarga bindus",
                    "hi": f"{_planet_hi(planet)} {bindus} अष्टकवर्ग बिंदु वाली राशि में गोचर कर रहा है",
                }))
            elif bindus <= 2:
                contributions.append((-0.3, {
                    "en": f"{planet} transits a sign with only {bindus} Ashtakavarga bindus",
                    "hi": f"{_planet_hi(planet)} केवल {bindus} अष्टकवर्ग बिंदु वाली राशि में गोचर कर रहा है",
                }))

    if double_transit_houses & set(config["houses"]):
        contributions.append((0.6, {
            "en": "Jupiter and Saturn are in double transit on this area's house",
            "hi": "गुरु और शनि इस क्षेत्र के भाव पर द्वि-गोचर में हैं",
        }))

    score = max(-2.0, min(2.0, sum(delta for delta, _ in contributions)))
    return score, contributions


_PHASE_LABEL_HI = {
    "phase_1_rising": "साढ़े साती का आरंभिक चरण",
    "phase_2_peak": "साढ़े साती का शिखर चरण",
    "phase_3_setting": "साढ़े साती का समापन चरण",
    "fourth_house_dhaiya": "चतुर्थ भाव ढैय्या",
    "eighth_house_dhaiya": "अष्टम भाव ढैय्या",
}


def _sade_sati_component(sade_sati_result: dict, on_date: date) -> tuple[float, list[tuple[float, dict]]]:
    iso = on_date.isoformat()
    for period in sade_sati_result["sade_sati_periods"]:
        if period["start"] <= iso <= period["end"]:
            penalty = SADE_SATI_PHASE_PENALTY[period["label"]]
            return penalty, [(penalty, {
                "en": f"Sade Sati {period['label'].replace('_', ' ')} is active",
                "hi": f"{_PHASE_LABEL_HI[period['label']]} सक्रिय है",
            })]
    for period in sade_sati_result["dhaiya_periods"]:
        if period["start"] <= iso <= period["end"]:
            return DHAIYA_PENALTY, [(DHAIYA_PENALTY, {
                "en": f"{period['label'].replace('_', ' ')} is active",
                "hi": f"{_PHASE_LABEL_HI[period['label']]} सक्रिय है",
            })]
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
    # Only the forecast window matters here - the lifetime timeline belongs to the Sade
    # Sati page. Scanning a century to answer a question about twelve months was 58% of
    # this whole function.
    sade_sati_result = sade_sati_compute(
        chart["planets"][_moon_index(chart)]["longitude"],
        datetime.fromisoformat(chart["birth"]["datetime_utc"]).date(),
        reference_date=start,
        window_start=start,
        window_end=range_end,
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

            rating_hi = {"strong": "मजबूत", "moderate": "मध्यम", "weak": "सीमित"}[natal_areas[area]["strength_rating"]]
            weighted_contributions = (
                [(WEIGHTS["natal_promise"] * natal_score, {
                    "en": f"Natal promise: {natal_areas[area]['strength_rating']} life area ({natal_score:+.2f})",
                    "hi": f"जन्मकालीन संभावना: {rating_hi} जीवन-क्षेत्र ({natal_score:+.2f})",
                })]
                + [(WEIGHTS["dasha"] * delta, text) for delta, text in dasha_contributions]
                + [(WEIGHTS["transit"] * delta, text) for delta, text in transit_contributions]
                + [(WEIGHTS["sade_sati"] * delta, text) for delta, text in sadesati_contributions]
            )
            ranked = sorted(weighted_contributions, key=lambda item: abs(item[0]), reverse=True)[:3]

            areas_out[area].append({
                "month": key, "score": round(score, 2), "label": label,
                "reasons_en": [text["en"] for _, text in ranked],
                "reasons_hi": [text["hi"] for _, text in ranked],
                "key_dates": month_events,
            })

    return {"weights": WEIGHTS, "months": month_list, "areas": areas_out}
