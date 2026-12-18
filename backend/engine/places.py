from __future__ import annotations

from pathlib import Path

from timezonefinder import TimezoneFinder

DATA_FILE = Path(__file__).resolve().parents[1] / "data" / "cities15000.txt"
_finder = TimezoneFinder()


def timezone_for(latitude: float, longitude: float) -> str:
    return _finder.timezone_at(lng=longitude, lat=latitude) or "UTC"


def search_places(query: str, limit: int = 10) -> list[dict]:
    needle = query.strip().casefold()
    if not needle or not DATA_FILE.exists():
        return []
    matches = []
    with DATA_FILE.open("r", encoding="utf-8") as handle:
        for line in handle:
            fields = line.rstrip("\n").split("\t")
            if len(fields) < 19:
                continue
            name, asciiname, lat, lon, country, admin1, timezone_name = fields[1], fields[2], fields[4], fields[5], fields[8], fields[10], fields[17]
            searchable = f"{name} {asciiname} {admin1} {country}".casefold()
            if needle in searchable:
                matches.append({
                    "name": name,
                    "ascii_name": asciiname,
                    "latitude": float(lat),
                    "longitude": float(lon),
                    "country_code": country,
                    "admin1_code": admin1,
                    "timezone": timezone_name,
                })
                if len(matches) >= limit:
                    break
    return matches
