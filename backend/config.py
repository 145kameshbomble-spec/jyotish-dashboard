"""All runtime configuration is read from environment variables here, so there is a
single place to see what the deployed service depends on (Render env vars, local
.env). Nothing in this module writes to disk.
"""
from __future__ import annotations

import os
from pathlib import Path

_BACKEND_DIR = Path(__file__).resolve().parent


def _csv_env(name: str, default: str) -> list[str]:
    raw = os.environ.get(name, default)
    return [item.strip() for item in raw.split(",") if item.strip()]


# Comma-separated list of origins allowed to call the API (CORS). Defaults to the
# local Next.js dev server; set explicitly in production (e.g. the Vercel URL).
ALLOWED_ORIGINS = _csv_env("ALLOWED_ORIGINS", "http://localhost:3000")

# Swiss Ephemeris data directory (sepl_18.se1 / semo_18.se1 / seas_18.se1).
EPHE_PATH = Path(os.environ.get("EPHE_PATH", str(_BACKEND_DIR / "data" / "ephe")))

# Compact, committed SQLite place-search database (see backend/scripts/build_places_db.py).
PLACES_DB_PATH = Path(os.environ.get("GEONAMES_DATA", str(_BACKEND_DIR / "data" / "places.sqlite3")))
