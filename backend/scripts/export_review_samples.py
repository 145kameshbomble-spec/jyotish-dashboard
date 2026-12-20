"""Exports anonymised sample outputs for review by experienced jyotishis.

Each sample is a complete reading - placements, yogas/doshas with their sources, life
areas, remedies, a 12-month forecast and the KP view - with no name and no place, only
the chart data a reviewer needs. The birth moments are synthetic and spread across
eras, latitudes and lagnas so reviewers see a range rather than thirty variations of
one chart.

    python backend/scripts/export_review_samples.py [output_dir] [count]
"""
from __future__ import annotations

import json
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

from backend.engine.chart import build_chart
from backend.forecast.monthly_score import forecast_life_areas
from backend.kp.chart import build_kp_chart
from backend.remedies.engine import dosha_remedies, planet_remedies
from backend.rules.engine import evaluate_doshas, evaluate_yogas
from backend.rules.readings import all_readings
from backend.rules.synthesis import all_life_areas

# Spread across hemispheres, eras and time zones, including the awkward cases
# (pre-1955 India, a DST birth, a near-midnight birth, high latitude).
LOCATIONS = [
    ("Asia/Kolkata", 28.6139, 77.2090),
    ("Asia/Kolkata", 12.9716, 77.5946),
    ("Asia/Kolkata", 19.0760, 72.8777),
    ("Asia/Kathmandu", 27.7172, 85.3240),
    ("Europe/London", 51.5072, -0.1276),
    ("America/New_York", 40.7128, -74.0060),
    ("Australia/Sydney", -33.8688, 151.2093),
    ("Africa/Johannesburg", -33.9249, 18.4241),
    ("Asia/Tokyo", 35.6762, 139.6503),
    ("America/Anchorage", 61.2181, -149.9003),
]
START = datetime(1944, 6, 15, 10, 30)


def _sample_moments(count: int) -> list[datetime]:
    """Deterministic spread: each sample steps roughly 2.4 years and 2h17m from the
    last, so lagnas, seasons and eras all vary without any randomness."""
    return [START + timedelta(days=int(880 * index), minutes=int(137 * index)) for index in range(count)]


def build_sample(index: int, moment: datetime, timezone_name: str, latitude: float, longitude: float) -> dict:
    chart = build_chart(
        name=f"Sample {index:02d}", birth_local=moment, latitude=latitude,
        longitude=longitude, timezone_name=timezone_name, uncertainty_minutes=15,
    )
    chart["yogas"] = evaluate_yogas(chart)
    chart["doshas"] = evaluate_doshas(chart)
    chart["readings"] = all_readings(chart)
    chart["life_areas"] = all_life_areas(chart)
    chart["remedies"] = {"planets": planet_remedies(chart), "doshas": dosha_remedies(chart)}

    forecast = forecast_life_areas(chart, start=date(2027, 1, 1), months=12)
    birth_utc = datetime.fromisoformat(chart["birth"]["datetime_utc"])
    kp = build_kp_chart(birth_utc, latitude, longitude)

    # Anonymise: the reviewer needs the chart, not the person or the city.
    chart["name"] = f"Sample {index:02d}"
    chart["birth"].pop("place_name", None)

    return {
        "sample_id": f"sample_{index:02d}",
        "for_review_by": "experienced jyotishi",
        "birth": {
            "datetime_local": chart["birth"]["datetime_local"],
            "timezone": chart["birth"]["timezone"],
            "utc_offset": chart["birth"]["utc_offset"],
            "latitude": latitude, "longitude": longitude,
            "note": "Synthetic birth moment. No real person is represented.",
        },
        "lagna": chart["lagna"],
        "planets": chart["planets"],
        "panchang": chart["panchang"],
        "dasha_first_three": chart["dasha"]["mahadashas"][:3],
        "yogas_present": [y for y in chart["yogas"] if y["status"] != "absent"],
        "doshas_present_or_cancelled": [d for d in chart["doshas"] if d["status"] != "absent"],
        "life_areas": chart["life_areas"],
        "remedies": chart["remedies"],
        "forecast_12_months": forecast,
        "kp_view": {"cusps": kp["cusps"], "significators": kp["significators"],
                    "ruling_planets": kp["ruling_planets"]},
        "reviewer_prompts": [
            "Does the lagna, and each planet's sign/nakshatra/pada, match your own calculation?",
            "Are the yogas and doshas correctly identified, and are the cancellations applied correctly?",
            "Is any rule text overstated, fatalistic, or stronger than the chart supports?",
            "Are the remedies appropriate, and is the gemstone (where offered) genuinely for a functional benefic?",
            "Does the 12-month forecast read as reasonable, given the natal promise and dashas?",
            "Which of the `needs_review` sources can you confirm against a printed text?",
        ],
    }


def main(output_dir: Path, count: int) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    index_rows = []
    for index, moment in enumerate(_sample_moments(count), start=1):
        timezone_name, latitude, longitude = LOCATIONS[(index - 1) % len(LOCATIONS)]
        sample = build_sample(index, moment, timezone_name, latitude, longitude)
        path = output_dir / f"{sample['sample_id']}.json"
        path.write_text(json.dumps(sample, ensure_ascii=False, indent=2), encoding="utf-8")
        index_rows.append({
            "sample_id": sample["sample_id"],
            "birth_local": sample["birth"]["datetime_local"],
            "timezone": timezone_name,
            "lagna": sample["lagna"]["sign"],
            "yogas_present": len(sample["yogas_present"]),
            "doshas_flagged": len(sample["doshas_present_or_cancelled"]),
        })

    (output_dir / "index.json").write_text(json.dumps(index_rows, indent=2), encoding="utf-8")
    print(f"Wrote {len(index_rows)} samples to {output_dir}")
    for row in index_rows:
        print(f"  {row['sample_id']}  {row['birth_local'][:16]}  {row['timezone']:<20} "
              f"lagna={row['lagna']:<12} yogas={row['yogas_present']:<3} doshas={row['doshas_flagged']}")


if __name__ == "__main__":
    target = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("review_samples")
    sample_count = int(sys.argv[2]) if len(sys.argv) > 2 else 30
    main(target, sample_count)
