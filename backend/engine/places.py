from __future__ import annotations

import sqlite3

from timezonefinder import TimezoneFinder

from backend.config import PLACES_DB_PATH

# in_memory=False (the default): shortcut/boundary data is read from disk per lookup
# rather than loaded wholesale, which is what keeps this light under a 512 MB cap.
_finder = TimezoneFinder(in_memory=False)


def timezone_for(latitude: float, longitude: float) -> str:
    return _finder.timezone_at(lng=longitude, lat=latitude) or "UTC"


def _connect() -> sqlite3.Connection:
    # mode=ro: guarantees this process can never write to the committed database file.
    return sqlite3.connect(f"file:{PLACES_DB_PATH.as_posix()}?mode=ro", uri=True)


def search_places(query: str, limit: int = 10) -> list[dict]:
    needle = query.strip()
    if not needle or not PLACES_DB_PATH.exists():
        return []

    with _connect() as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            """
            SELECT name, country_code, admin1_code, latitude, longitude, timezone, population
            FROM cities
            WHERE name LIKE ? COLLATE NOCASE
            ORDER BY population DESC
            LIMIT ?
            """,
            (f"%{needle}%", limit),
        ).fetchall()

    return [dict(row) for row in rows]
