from __future__ import annotations

import logging
import os
from contextlib import asynccontextmanager
from datetime import date, datetime

from fastapi import Cookie, FastAPI, Header, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from backend.config import ALLOWED_ORIGINS
from backend.engine.chart import build_chart
from backend.engine.places import search_places, timezone_for
from backend.forecast.daily import daily_report
from backend.forecast.monthly_score import forecast_life_areas
from backend.forecast.sade_sati import compute as sade_sati_compute
from backend.matching.milan import milan
from backend.numerology.chaldean import report as numerology_report
from backend.accounts import service as accounts_service
from backend.accounts.crypto import InsecureEncryptionKey, encryption_is_production_ready
from backend.accounts.models import get_session as accounts_session
from backend.accounts.models import user_for_session
from backend.api.monitoring import init_monitoring
from backend.api.runtime import chart_cache, forecast_cache, rate_limiter
from backend.ask.engine import answer_question
from backend.kp.chart import build_kp_chart
from backend.rectification.engine import rectify
from backend.rectification.events import EVENT_TYPES
from backend.remedies.engine import dosha_remedies, planet_remedies
from backend.rules.engine import evaluate_doshas, evaluate_yogas
from backend.rules.plain_summary import plain_summary
from backend.rules.readings import all_readings
from backend.rules.synthesis import all_life_areas

try:
    import resource
except ImportError:  # Windows has no `resource` module; Render's containers are Linux.
    resource = None

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logger = logging.getLogger("jyotish.startup")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_monitoring()
    # Fail fast and loudly rather than on the first profile save, so a misconfigured
    # production deploy never reaches the point of storing birth data under the
    # publicly-known development key.
    if os.environ.get("ENVIRONMENT", "development").strip().lower() == "production":
        if not encryption_is_production_ready():
            raise InsecureEncryptionKey(
                "ENVIRONMENT=production but ENCRYPTION_KEY is not set. Generate one with "
                "`python -m backend.scripts.generate_key` and set it before starting."
            )
        logger.info("Encryption key: loaded from the environment")
    elif not encryption_is_production_ready():
        logger.warning("Encryption key: development fallback in use - do not run like this in production")

    if accounts_service.accounts_enabled():
        logger.info("Accounts: ENABLED")
        if accounts_service.dev_magic_links_are_exposed():
            # The first public deploy of this app did exactly this, and handed a working
            # sign-in token to anyone who asked, for any address.
            logger.warning(
                "SECURITY: accounts are enabled but ENVIRONMENT is not 'production', so "
                "/api/auth/magic-link returns a working sign-in link to any caller for "
                "any email address. Acceptable only on a developer machine."
            )
    else:
        logger.info("Accounts: disabled (set ACCOUNTS_ENABLED=true to serve sign-in and profiles)")
    if resource is not None:
        peak_kb = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        logger.info("Startup peak memory: %.1f MB", peak_kb / 1024)
    else:
        logger.info("Startup peak memory: unavailable on this platform")
    yield


app = FastAPI(title="Jyotish Dashboard API", version="1.0", docs_url="/docs", openapi_url="/openapi.json", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=ALLOWED_ORIGINS, allow_credentials=True, allow_methods=["*"], allow_headers=["*"])


@app.middleware("http")
async def rate_limit_middleware(request: Request, call_next):
    """Applied to the compute-heavy API surface only - health checks and docs stay
    free so uptime monitoring never trips the limiter."""
    path = request.url.path
    if path.startswith("/api/") and request.method in ("POST", "GET"):
        client_id = request.headers.get("x-forwarded-for", "").split(",")[0].strip() or (
            request.client.host if request.client else "unknown")
        allowed, remaining, retry_after = rate_limiter.check(client_id)
        if not allowed:
            return JSONResponse(
                status_code=429,
                headers={"Retry-After": str(retry_after)},
                content={
                    "detail": "Too many requests. Please wait a moment and try again.",
                    "retry_after_seconds": retry_after,
                },
            )
        response = await call_next(request)
        response.headers["X-RateLimit-Remaining"] = str(remaining)
        return response
    return await call_next(request)


@app.get("/health")
def health_check() -> dict:
    return {"status": "ok"}


@app.get("/api/runtime/stats")
def runtime_stats() -> dict:
    """Operational visibility without exposing anything about users or their charts."""
    return {
        "chart_cache": chart_cache.stats(),
        "forecast_cache": forecast_cache.stats(),
        "rate_limit": {"requests": rate_limiter.limit, "window_seconds": rate_limiter.window},
        "encryption_key_from_environment": encryption_is_production_ready(),
        "error_monitoring_configured": bool(os.environ.get("SENTRY_DSN")),
        "accounts_enabled": accounts_service.accounts_enabled(),
    }


class ChartRequest(BaseModel):
    name: str = Field(min_length=1)
    date_of_birth: str
    time_of_birth: str
    time_uncertain_minutes: int = Field(default=0, ge=0, le=180)
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    place_name: str | None = None
    timezone: str | None = None
    ayanamsa: str = "lahiri"
    node_type: str = "mean"
    chart_style: str = "north"
    language: str = "en"
    year_days: float = Field(default=365.25, gt=360, lt=366)


@app.get("/api/health")
def health() -> dict:
    return {"status": "ok", "schema_version": "1.0"}


@app.get("/api/places")
def places(q: str = Query(default="", min_length=0), limit: int = Query(default=10, ge=1, le=50)) -> dict:
    return {"query": q, "places": search_places(q, limit)}


def _build_full_chart(request: ChartRequest) -> dict:
    cache_key = chart_cache.key_for(request.model_dump())
    cached = chart_cache.get(cache_key)
    if cached is not None:
        return cached

    try:
        local = datetime.fromisoformat(f"{request.date_of_birth}T{request.time_of_birth}")
    except ValueError as exc:
        raise HTTPException(status_code=422, detail="Invalid date or time format") from exc

    timezone_name = request.timezone or timezone_for(request.latitude, request.longitude)
    try:
        result = build_chart(
            name=request.name,
            birth_local=local,
            latitude=request.latitude,
            longitude=request.longitude,
            timezone_name=timezone_name,
            uncertainty_minutes=request.time_uncertain_minutes,
            ayanamsa=request.ayanamsa,
            node_type=request.node_type,
            chart_style=request.chart_style,
            language=request.language,
            year_days=request.year_days,
        )
        result["yogas"] = evaluate_yogas(result)
        result["doshas"] = evaluate_doshas(result)
        result["readings"] = all_readings(result)
        result["life_areas"] = all_life_areas(result)
        # Written last, because it summarises the life areas as well as the chart.
        result["plain_summary"] = plain_summary(result)
        result["remedies"] = {
            "planets": planet_remedies(result),
            "doshas": dosha_remedies(result),
        }
        chart_cache.put(cache_key, result)
        return result
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.post("/api/chart")
async def chart(request: ChartRequest) -> dict:
    return _build_full_chart(request)


class MonthlyForecastRequest(ChartRequest):
    start: str | None = None  # YYYY-MM-DD, defaults to the first of the current month
    months: int = Field(default=24, ge=1, le=60)


class DailyForecastRequest(ChartRequest):
    target_date: str | None = None  # YYYY-MM-DD, defaults to today


class SadeSatiRequest(ChartRequest):
    reference_date: str | None = None  # YYYY-MM-DD, defaults to today
    horizon_years: int = Field(default=100, ge=1, le=120)


def _moon_longitude(result: dict) -> float:
    return next(p["longitude"] for p in result["planets"] if p["name"] == "Moon")


@app.post("/api/forecast/monthly")
async def forecast_monthly(request: MonthlyForecastRequest) -> dict:
    """The most expensive endpoint, and the one three tabs all ask for the same twelve
    months of. Cached on the same terms as the chart: a pure function of its inputs."""
    cache_key = forecast_cache.key_for(request.model_dump())
    cached = forecast_cache.get(cache_key)
    if cached is not None:
        return cached

    result = _build_full_chart(request)
    try:
        start = date.fromisoformat(request.start) if request.start else None
        forecast = forecast_life_areas(result, start=start, months=request.months)
    except Exception as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    forecast_cache.put(cache_key, forecast)
    return forecast


@app.post("/api/forecast/daily")
async def forecast_daily(request: DailyForecastRequest) -> dict:
    result = _build_full_chart(request)
    try:
        target = date.fromisoformat(request.target_date) if request.target_date else date.today()
        return daily_report(target, request.latitude, request.longitude, _moon_longitude(result), request.ayanamsa, request.node_type)
    except Exception as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.post("/api/forecast/sade-sati")
async def forecast_sade_sati(request: SadeSatiRequest) -> dict:
    result = _build_full_chart(request)
    try:
        reference = date.fromisoformat(request.reference_date) if request.reference_date else date.today()
        birth_date = datetime.fromisoformat(result["birth"]["datetime_utc"]).date()
        return sade_sati_compute(
            _moon_longitude(result), birth_date, reference_date=reference,
            horizon_years=request.horizon_years, ayanamsa=request.ayanamsa, node_type=request.node_type,
        )
    except Exception as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


class LifeEvent(BaseModel):
    type: str
    date: str  # YYYY-MM-DD


class RectifyRequest(ChartRequest):
    window_start: str  # HH:MM
    window_end: str    # HH:MM
    life_events: list[LifeEvent] = Field(min_length=1)
    step_minutes: int = Field(default=1, ge=1, le=30)


class MatchRequest(BaseModel):
    bride: ChartRequest
    groom: ChartRequest


class NumerologyRequest(BaseModel):
    name: str = Field(min_length=1)
    date_of_birth: str  # YYYY-MM-DD


@app.get("/api/rectify/event-types")
def rectify_event_types() -> dict:
    return {
        "event_types": [
            {"type": key, "label_en": config["label_en"], "label_hi": config["label_hi"],
             "houses": config["houses"], "karakas": config["karakas"]}
            for key, config in EVENT_TYPES.items()
        ]
    }


@app.post("/api/rectify")
async def rectify_birth_time(request: RectifyRequest) -> dict:
    try:
        birth_date = date.fromisoformat(request.date_of_birth)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail="Invalid date of birth") from exc

    timezone_name = request.timezone or timezone_for(request.latitude, request.longitude)
    try:
        return rectify(
            birth_date=birth_date,
            window_start=request.window_start,
            window_end=request.window_end,
            latitude=request.latitude,
            longitude=request.longitude,
            timezone_name=timezone_name,
            life_events=[event.model_dump() for event in request.life_events],
            step_minutes=request.step_minutes,
            year_days=request.year_days,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.post("/api/match")
async def match_charts(request: MatchRequest) -> dict:
    bride = _build_full_chart(request.bride)
    groom = _build_full_chart(request.groom)
    try:
        return milan(bride, groom)
    except Exception as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.post("/api/numerology")
async def numerology(request: NumerologyRequest) -> dict:
    try:
        return numerology_report(request.name, date.fromisoformat(request.date_of_birth))
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


# --------------------------------------------------------------- KP (Phase 5)

@app.post("/api/kp/chart")
async def kp_chart(request: ChartRequest) -> dict:
    """KP is deliberately its own endpoint rather than extra keys on /api/chart: it uses
    a different ayanamsa and house system, and merging the two would invite reading one
    system's houses with the other's significators."""
    result = _build_full_chart(request)
    try:
        birth_utc = datetime.fromisoformat(result["birth"]["datetime_utc"])
        return build_kp_chart(birth_utc, request.latitude, request.longitude, request.node_type)
    except Exception as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


# ---------------------------------------------------- Ask your chart (Phase 5)

class AskRequest(ChartRequest):
    question: str = Field(min_length=1, max_length=500)
    include_forecast: bool = True


@app.post("/api/ask")
async def ask(request: AskRequest) -> dict:
    result = _build_full_chart(request)
    forecast = None
    if request.include_forecast:
        try:
            forecast = forecast_life_areas(result, months=12)
        except Exception:  # a forecast failure must not take the whole answer down
            forecast = None
    return answer_question(request.question, result, forecast, locale=request.language)


# ------------------------------------------------------- Accounts (Phase 5)

class EmailRequest(BaseModel):
    email: str = Field(min_length=3, max_length=320)


class TokenRequest(BaseModel):
    token: str = Field(min_length=10)


class SaveProfileRequest(BaseModel):
    label: str = Field(min_length=1, max_length=120)
    relationship: str | None = None
    birth_data: ChartRequest


def _require_accounts_enabled() -> None:
    """Every account and auth route goes through this.

    404 rather than 403, because when the feature is off it genuinely is not part of
    this deployment's surface - there is nothing to probe or sign in to.
    """
    if not accounts_service.accounts_enabled():
        raise HTTPException(status_code=404, detail="Accounts are not enabled on this deployment")


def _require_user(session_token: str | None):
    _require_accounts_enabled()
    if not session_token:
        raise HTTPException(status_code=401, detail="Sign in to use saved profiles")
    with accounts_session() as session:
        user = user_for_session(session, session_token)
        if user is None:
            raise HTTPException(status_code=401, detail="This session has expired. Please sign in again.")
        # detach a lightweight copy so callers do not hold an open session
        return type("CurrentUser", (), {"id": user.id, "email": user.email, "created_at": user.created_at})()


def _session_token(authorization: str | None, cookie: str | None) -> str | None:
    if authorization and authorization.lower().startswith("bearer "):
        return authorization[7:].strip()
    return cookie


@app.post("/api/auth/magic-link")
def auth_magic_link(request: EmailRequest) -> dict:
    _require_accounts_enabled()
    try:
        return accounts_service.request_magic_link(request.email)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.post("/api/auth/verify")
def auth_verify(request: TokenRequest) -> dict:
    _require_accounts_enabled()
    try:
        return accounts_service.verify_magic_link(request.token)
    except ValueError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc


@app.post("/api/auth/sign-out")
def auth_sign_out(authorization: str | None = Header(default=None),
                  session_token: str | None = Cookie(default=None)) -> dict:
    token = _session_token(authorization, session_token)
    return accounts_service.sign_out(token) if token else {"signed_out": True}


@app.get("/api/account/profiles")
def account_profiles(authorization: str | None = Header(default=None),
                     session_token: str | None = Cookie(default=None)) -> dict:
    user = _require_user(_session_token(authorization, session_token))
    return {"profiles": accounts_service.list_profiles(user)}


@app.post("/api/account/profiles")
def account_save_profile(request: SaveProfileRequest,
                         authorization: str | None = Header(default=None),
                         session_token: str | None = Cookie(default=None)) -> dict:
    user = _require_user(_session_token(authorization, session_token))
    try:
        return accounts_service.save_profile(user, request.label, request.relationship,
                                             request.birth_data.model_dump())
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.delete("/api/account/profiles/{profile_id}")
def account_delete_profile(profile_id: int,
                           authorization: str | None = Header(default=None),
                           session_token: str | None = Cookie(default=None)) -> dict:
    user = _require_user(_session_token(authorization, session_token))
    try:
        return accounts_service.delete_profile(user, profile_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.get("/api/account/export")
def account_export(authorization: str | None = Header(default=None),
                   session_token: str | None = Cookie(default=None)) -> dict:
    user = _require_user(_session_token(authorization, session_token))
    return accounts_service.export_everything(user)


@app.delete("/api/account")
def account_delete_everything(authorization: str | None = Header(default=None),
                              session_token: str | None = Cookie(default=None)) -> dict:
    user = _require_user(_session_token(authorization, session_token))
    return accounts_service.delete_everything(user)
