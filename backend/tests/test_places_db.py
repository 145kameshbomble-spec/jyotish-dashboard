from backend.config import PLACES_DB_PATH
from backend.engine.places import search_places


def test_places_db_file_exists_and_is_compact():
    assert PLACES_DB_PATH.exists(), "run backend/scripts/build_places_db.py to generate it"
    size_kb = PLACES_DB_PATH.stat().st_size / 1024
    assert size_kb < 5000, "places.sqlite3 should stay well under the raw GeoNames dump's size"


def test_search_places_finds_a_well_known_city():
    results = search_places("Delhi", limit=5)
    assert any(r["name"] == "New Delhi" for r in results)
    for r in results:
        assert set(r.keys()) == {"name", "country_code", "admin1_code", "latitude", "longitude", "timezone", "population"}


def test_search_places_is_case_insensitive_and_limited():
    results = search_places("london", limit=2)
    assert len(results) <= 2
    assert all("london" in r["name"].lower() for r in results)


def test_search_places_empty_query_returns_nothing():
    assert search_places("", limit=10) == []
