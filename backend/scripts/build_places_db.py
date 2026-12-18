"""One-time conversion: GeoNames cities15000.txt -> a compact, committed SQLite file.

The raw GeoNames dump (~8 MB, full of alternate names in dozens of scripts we never
use) is not committed - see .gitignore. Only this compact database, holding just the
fields the app actually reads (name, country, admin1, lat, lon, timezone, population),
is. Re-run this whenever the GeoNames source is refreshed:

    python backend/scripts/build_places_db.py [source.txt] [output.sqlite3]
"""
from __future__ import annotations

import sqlite3
import sys
from pathlib import Path

DEFAULT_SOURCE = Path(__file__).resolve().parents[1] / "data" / "cities15000.txt"
DEFAULT_OUTPUT = Path(__file__).resolve().parents[1] / "data" / "places.sqlite3"


def build(source: Path, output: Path) -> int:
    if output.exists():
        output.unlink()
    conn = sqlite3.connect(output)
    conn.execute(
        """
        CREATE TABLE cities (
            name TEXT NOT NULL,
            country_code TEXT,
            admin1_code TEXT,
            latitude REAL NOT NULL,
            longitude REAL NOT NULL,
            timezone TEXT,
            population INTEGER
        )
        """
    )

    rows = []
    with source.open("r", encoding="utf-8") as handle:
        for line in handle:
            fields = line.rstrip("\n").split("\t")
            if len(fields) < 19:
                continue
            name, lat, lon, country, admin1, population, timezone_name = (
                fields[1], fields[4], fields[5], fields[8], fields[10], fields[14], fields[17],
            )
            rows.append((name, country, admin1, float(lat), float(lon), timezone_name, int(population or 0)))

    conn.executemany(
        "INSERT INTO cities (name, country_code, admin1_code, latitude, longitude, timezone, population) "
        "VALUES (?, ?, ?, ?, ?, ?, ?)",
        rows,
    )
    conn.execute("CREATE INDEX idx_cities_name ON cities (name COLLATE NOCASE)")
    conn.commit()
    conn.execute("VACUUM")
    conn.close()
    return len(rows)


if __name__ == "__main__":
    source = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_SOURCE
    output = Path(sys.argv[2]) if len(sys.argv) > 2 else DEFAULT_OUTPUT
    if not source.exists():
        raise SystemExit(
            f"Source file not found: {source}\n"
            "Download cities15000.zip from https://download.geonames.org/export/dump/ and extract it there first."
        )
    count = build(source, output)
    size_kb = output.stat().st_size / 1024
    print(f"Wrote {count} cities to {output} ({size_kb:.0f} KB)")
