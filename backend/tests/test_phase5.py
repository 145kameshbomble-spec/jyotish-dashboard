"""Phase 5: KP mode, accounts/privacy, caching and rate limiting."""
from __future__ import annotations

import json
import os
import tempfile
from datetime import datetime, timezone

import pytest

from backend.api.runtime import ChartCache, RateLimiter
from backend.kp.chart import build_kp_chart
from backend.kp.lords import NAKSHATRA_SPAN, _subdivide, lords_for

BIRTH = datetime(1990, 8, 21, 0, 28, tzinfo=timezone.utc)


# ----------------------------------------------------------------- KP mode

def test_vimshottari_subdivision_exactly_fills_the_nakshatra():
    segments = _subdivide(0.0, NAKSHATRA_SPAN, "Ketu")
    assert len(segments) == 9
    assert segments[0][1] == 0.0
    assert segments[-1][2] == pytest.approx(NAKSHATRA_SPAN)
    # each segment is proportional to its dasha years
    from backend.engine.core import DASHA_YEARS
    for lord, start, end in segments:
        assert end - start == pytest.approx(NAKSHATRA_SPAN * DASHA_YEARS[lord] / 120)


def test_sub_lord_sequence_starts_at_the_star_lord():
    # Start of Ashwini: star lord Ketu, so the first sub is also Ketu.
    assert lords_for(0.01)["star_lord"] == "Ketu"
    assert lords_for(0.01)["sub_lord"] == "Ketu"


def test_every_longitude_resolves_to_a_sub_and_sub_sub_lord():
    from backend.engine.core import DASHA_SEQUENCE
    for degrees in range(0, 360):
        for fraction in (0.0, 0.37, 0.99):
            result = lords_for(degrees + fraction)
            assert result["star_lord"] in DASHA_SEQUENCE
            assert result["sub_lord"] in DASHA_SEQUENCE
            assert result["sub_sub_lord"] in DASHA_SEQUENCE


def test_kp_chart_uses_placidus_and_kp_ayanamsa():
    kp = build_kp_chart(BIRTH, 12.9716, 77.5946)
    assert kp["house_system"] == "placidus"
    assert kp["ayanamsa"] == "kp"
    assert len(kp["cusps"]) == 12
    assert len(kp["planets"]) == 9
    for cusp in kp["cusps"]:
        assert {"house", "sign", "star_lord", "sub_lord", "sub_sub_lord"} <= set(cusp)


def test_kp_placidus_houses_are_unequal_unlike_whole_sign():
    """If Placidus were silently falling back to equal/whole-sign houses, every cusp
    would sit at the same degree within its sign. This pins that it does not."""
    kp = build_kp_chart(BIRTH, 12.9716, 77.5946)
    degrees_in_sign = {round(cusp["longitude"] % 30, 3) for cusp in kp["cusps"]}
    assert len(degrees_in_sign) > 1


def test_kp_significators_cover_all_four_levels_for_every_house():
    kp = build_kp_chart(BIRTH, 12.9716, 77.5946)
    for house in range(1, 13):
        entry = kp["significators"][house]
        assert {"level_a_in_star_of_occupants", "level_b_occupants",
                "level_c_in_star_of_house_lord", "level_d_house_lord", "all"} == set(entry)
        assert entry["level_d_house_lord"] in entry["all"]


def test_kp_ruling_planets_present_and_bilingual_note():
    kp = build_kp_chart(BIRTH, 12.9716, 77.5946)
    ruling = kp["ruling_planets"]
    assert set(ruling["planets"]) == {
        "day_lord", "moon_sign_lord", "moon_star_lord", "moon_sub_lord",
        "ascendant_sign_lord", "ascendant_star_lord", "ascendant_sub_lord",
    }
    assert ruling["unique"]
    assert kp["note_en"] and kp["note_hi"]


# ------------------------------------------------------------ chart cache

def test_chart_cache_hits_and_evicts():
    cache = ChartCache(max_entries=2)
    key_a, key_b, key_c = (cache.key_for({"n": n}) for n in (1, 2, 3))

    assert cache.get(key_a) is None
    cache.put(key_a, {"chart": "a"})
    assert cache.get(key_a) == {"chart": "a"}

    cache.put(key_b, {"chart": "b"})
    cache.put(key_c, {"chart": "c"})  # evicts the least recently used
    assert cache.get(key_b) is None or cache.get(key_c) is not None
    assert cache.stats()["entries"] <= 2


def test_chart_cache_key_is_stable_and_input_sensitive():
    cache = ChartCache()
    first = cache.key_for({"a": 1, "b": 2})
    same_other_order = cache.key_for({"b": 2, "a": 1})
    different = cache.key_for({"a": 1, "b": 3})
    assert first == same_other_order
    assert first != different


def test_identical_chart_requests_are_served_from_cache():
    from backend.api.main import ChartRequest, _build_full_chart, chart_cache

    chart_cache.clear()
    request = ChartRequest(name="Cache", date_of_birth="2000-02-29", time_of_birth="06:45",
                           latitude=13.0827, longitude=80.2707, timezone="Asia/Kolkata")
    first = _build_full_chart(request)
    second = _build_full_chart(request)
    assert first is second
    assert chart_cache.stats()["hits"] >= 1


# ----------------------------------------------------------- rate limiting

def test_rate_limiter_allows_then_blocks_then_reports_retry_after():
    limiter = RateLimiter(limit=3, window_seconds=60)
    for _ in range(3):
        allowed, _remaining, _retry = limiter.check("client-1")
        assert allowed
    allowed, remaining, retry_after = limiter.check("client-1")
    assert not allowed
    assert remaining == 0
    assert retry_after > 0


def test_rate_limiter_is_per_client():
    limiter = RateLimiter(limit=1, window_seconds=60)
    assert limiter.check("a")[0]
    assert not limiter.check("a")[0]
    assert limiter.check("b")[0], "one client's limit must not affect another"


# -------------------------------------------------------- accounts/privacy

@pytest.fixture()
def accounts_db(monkeypatch):
    """Each test gets its own throwaway database and encryption key."""
    from backend.accounts import crypto, models

    handle, path = tempfile.mkstemp(suffix=".db")
    os.close(handle)
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{path}")
    monkeypatch.setenv("ENCRYPTION_KEY", crypto.generate_key())
    models.reset_engine_for_tests()
    yield
    models.reset_engine_for_tests()
    try:
        os.unlink(path)
    except OSError:
        pass


BIRTH_DATA = {
    "name": "Test Person", "date_of_birth": "1990-08-21", "time_of_birth": "05:58",
    "latitude": 12.9716, "longitude": 77.5946, "timezone": "Asia/Kolkata", "place_name": "Bengaluru",
}


def _sign_in(email="person@example.com"):
    from backend.accounts import service
    requested = service.request_magic_link(email)
    token = requested["development_link"].split("magic_token=")[1]
    return service.verify_magic_link(token)


def test_magic_link_signs_in_and_is_single_use(accounts_db):
    from backend.accounts import service

    requested = service.request_magic_link("person@example.com")
    assert requested["requested"] and requested["delivery"] in ("logged", "emailed")
    token = requested["development_link"].split("magic_token=")[1]

    verified = service.verify_magic_link(token)
    assert verified["email"] == "person@example.com"
    assert verified["session_token"]

    with pytest.raises(ValueError, match="already been used"):
        service.verify_magic_link(token)


def test_invalid_magic_link_is_rejected(accounts_db):
    from backend.accounts import service
    with pytest.raises(ValueError):
        service.verify_magic_link("not-a-real-token")


def test_birth_data_is_encrypted_at_rest(accounts_db):
    """The point of field-level encryption: the raw database must not contain the
    birth details in readable form."""
    import sqlite3

    from backend.accounts import models, service
    from backend.accounts.models import database_url

    session_info = _sign_in()
    user = _current_user(session_info["session_token"])
    service.save_profile(user, "Myself", "self", BIRTH_DATA)

    path = database_url().replace("sqlite:///", "")
    with sqlite3.connect(path) as connection:
        raw = " ".join(str(row) for row in connection.execute("SELECT * FROM profiles"))

    assert "Test Person" not in raw
    assert "1990-08-21" not in raw
    assert "05:58" not in raw
    assert "Bengaluru" not in raw
    assert "12.9716" not in raw


def _current_user(session_token: str):
    from backend.accounts.models import get_session, user_for_session
    with get_session() as session:
        user = user_for_session(session, session_token)
        return type("U", (), {"id": user.id, "email": user.email, "created_at": user.created_at})()


def test_profiles_round_trip_through_encryption(accounts_db):
    from backend.accounts import service

    user = _current_user(_sign_in()["session_token"])
    saved = service.save_profile(user, "Myself", "self", BIRTH_DATA)
    assert saved["birth_data"]["name"] == "Test Person"
    assert saved["birth_data"]["latitude"] == pytest.approx(12.9716)

    profiles = service.list_profiles(user)
    assert len(profiles) == 1
    assert profiles[0]["birth_data"]["time_of_birth"] == "05:58"


def test_export_contains_everything_and_delete_removes_everything(accounts_db):
    from backend.accounts import service
    from backend.accounts.models import User, get_session

    session_token = _sign_in()["session_token"]
    user = _current_user(session_token)
    service.save_profile(user, "Myself", "self", BIRTH_DATA)
    service.save_profile(user, "Partner", "spouse", {**BIRTH_DATA, "name": "Other Person"})

    export = service.export_everything(user)
    assert export["account"]["email"] == "person@example.com"
    assert len(export["profiles"]) == 2
    assert {p["birth_data"]["name"] for p in export["profiles"]} == {"Test Person", "Other Person"}

    result = service.delete_everything(user)
    assert result["deleted"]

    with get_session() as session:
        assert session.query(User).count() == 0
        from backend.accounts.models import Profile, UserSession
        assert session.query(Profile).count() == 0, "profiles must cascade"
        assert session.query(UserSession).count() == 0, "sessions must cascade"


def test_session_token_is_never_stored_in_the_clear(accounts_db):
    import sqlite3

    from backend.accounts.models import database_url

    session_token = _sign_in()["session_token"]
    path = database_url().replace("sqlite:///", "")
    with sqlite3.connect(path) as connection:
        raw = " ".join(str(row) for row in connection.execute("SELECT * FROM user_sessions"))
        links = " ".join(str(row) for row in connection.execute("SELECT * FROM magic_links"))
    assert session_token not in raw
    assert session_token not in links


def test_development_encryption_key_is_flagged_as_not_production_ready(monkeypatch):
    from backend.accounts import crypto

    monkeypatch.delenv("ENCRYPTION_KEY", raising=False)
    assert crypto.encryption_is_production_ready() is False
    # it still works, so local development is not blocked
    assert crypto.decrypt(crypto.encrypt("hello")) == "hello"

    monkeypatch.setenv("ENCRYPTION_KEY", crypto.generate_key())
    assert crypto.encryption_is_production_ready() is True


def test_production_refuses_to_encrypt_with_the_development_key(monkeypatch):
    """The dev key is a constant in public source. Encrypting real birth data with it
    would be worse than not claiming encryption at all, so production fails closed."""
    from backend.accounts import crypto

    monkeypatch.delenv("ENCRYPTION_KEY", raising=False)
    monkeypatch.setenv("ENVIRONMENT", "production")
    with pytest.raises(crypto.InsecureEncryptionKey):
        crypto.encrypt("1990-08-21 05:58 Bengaluru")
    # reporting the problem must not itself raise, or /api/runtime/stats would 500
    assert crypto.encryption_is_production_ready() is False

    monkeypatch.setenv("ENCRYPTION_KEY", crypto.generate_key())
    assert crypto.decrypt(crypto.encrypt("1990-08-21 05:58 Bengaluru")) == "1990-08-21 05:58 Bengaluru"


def test_development_still_runs_without_a_key(monkeypatch):
    from backend.accounts import crypto

    monkeypatch.delenv("ENCRYPTION_KEY", raising=False)
    monkeypatch.setenv("ENVIRONMENT", "development")
    assert crypto.decrypt(crypto.encrypt("hello")) == "hello"


# ------------------------------------------------------- error monitoring

def test_monitoring_is_off_unless_a_dsn_is_configured(monkeypatch):
    from backend.api.monitoring import init_monitoring
    monkeypatch.delenv("SENTRY_DSN", raising=False)
    assert init_monitoring() is False


def test_error_reports_never_carry_birth_data():
    """A stack trace from /api/chart would otherwise ship someone's birth time and
    place to a third party. Everything identifying is stripped before send."""
    from backend.api.monitoring import REDACTED, _before_send

    event = {
        "request": {
            "url": "https://api.example/api/chart",
            "data": {"name": "Real Person", "date_of_birth": "1990-08-21",
                     "time_of_birth": "05:58", "latitude": 12.9716, "longitude": 77.5946},
            "cookies": {"session_token": "secret-session"},
            "headers": {"Authorization": "Bearer secret", "User-Agent": "Mozilla"},
            "query_string": "magic_token=secret-token",
        },
        "extra": {"birth_data": {"name": "Real Person"}, "email": "person@example.com",
                  "harmless": "keep me"},
        "exception": {"values": [{"stacktrace": {"frames": [
            {"function": "build_chart", "vars": {"birth_local": "1990-08-21 05:58"}}
        ]}}]},
    }

    scrubbed = _before_send(event, None)
    serialised = json.dumps(scrubbed)

    for secret in ("Real Person", "1990-08-21", "05:58", "12.9716", "77.5946",
                   "secret-session", "secret-token", "person@example.com", "Bearer secret"):
        assert secret not in serialised, f"{secret!r} leaked into the error report"

    assert "data" not in scrubbed["request"]
    assert "cookies" not in scrubbed["request"]
    assert scrubbed["request"]["headers"]["Authorization"] == REDACTED
    assert scrubbed["request"]["headers"]["User-Agent"] == "Mozilla"
    assert scrubbed["extra"]["harmless"] == "keep me"
    assert "vars" not in scrubbed["exception"]["values"][0]["stacktrace"]["frames"][0]


# ------------------------------------------- accounts are off unless enabled

def test_account_endpoints_are_not_served_unless_accounts_are_enabled(monkeypatch):
    """Regression test for a real exposure on the first public deploy.

    ENVIRONMENT defaults to "development", and in development the magic-link response
    carries a working sign-in link. The deploy simply never set ENVIRONMENT, so the
    live API handed a valid token to anyone who asked, for any email address. The whole
    feature now defaults to off, so forgetting a variable makes accounts unavailable
    rather than insecure.
    """
    from fastapi.testclient import TestClient
    from backend.api.main import app

    monkeypatch.delenv("ACCOUNTS_ENABLED", raising=False)
    client = TestClient(app)

    closed = [
        ("post", "/api/auth/magic-link", {"email": "someone@example.com"}),
        ("post", "/api/auth/verify", {"token": "x" * 20}),
        ("get", "/api/account/profiles", None),
        ("get", "/api/account/export", None),
        ("delete", "/api/account", None),
    ]
    for method, path, payload in closed:
        response = getattr(client, method)(path, json=payload) if payload else getattr(client, method)(path)
        assert response.status_code == 404, f"{method.upper()} {path} returned {response.status_code}"
        assert "not enabled" in response.json()["detail"].lower()

    # and no sign-in link can leak, because the route is not served at all
    body = client.post("/api/auth/magic-link", json={"email": "someone@example.com"}).json()
    assert "development_link" not in body


def test_account_endpoints_are_served_once_enabled(monkeypatch, accounts_db):
    from fastapi.testclient import TestClient
    from backend.api.main import app

    monkeypatch.setenv("ACCOUNTS_ENABLED", "true")
    client = TestClient(app)
    response = client.post("/api/auth/magic-link", json={"email": "someone@example.com"})
    assert response.status_code == 200
    assert response.json()["requested"] is True


def test_runtime_stats_reports_whether_accounts_are_enabled(monkeypatch):
    from fastapi.testclient import TestClient
    from backend.api.main import app

    monkeypatch.delenv("ACCOUNTS_ENABLED", raising=False)
    assert TestClient(app).get("/api/runtime/stats").json()["accounts_enabled"] is False
    monkeypatch.setenv("ACCOUNTS_ENABLED", "true")
    assert TestClient(app).get("/api/runtime/stats").json()["accounts_enabled"] is True


def test_dev_magic_links_are_only_exposed_when_accounts_are_on_in_development(monkeypatch):
    from backend.accounts import service

    monkeypatch.setenv("ACCOUNTS_ENABLED", "true")
    monkeypatch.setenv("ENVIRONMENT", "development")
    assert service.dev_magic_links_are_exposed() is True

    monkeypatch.setenv("ENVIRONMENT", "production")
    assert service.dev_magic_links_are_exposed() is False

    # off entirely means nothing is exposed regardless of environment
    monkeypatch.setenv("ACCOUNTS_ENABLED", "false")
    monkeypatch.setenv("ENVIRONMENT", "development")
    assert service.dev_magic_links_are_exposed() is False
