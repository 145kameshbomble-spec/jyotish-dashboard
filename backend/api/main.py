from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from datetime import date, datetime

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from backend.config import ALLOWED_ORIGINS
from backend.engine.chart import build_chart
from backend.engine.places import search_places, timezone_for
from backend.forecast.daily import daily_report
from backend.forecast.monthly_score import forecast_life_areas
from backend.forecast.sade_sati import compute as sade_sati_compute
from backend.remedies.engine import dosha_remedies, planet_remedies
from backend.rules.engine import evaluate_doshas, evaluate_yogas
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
    if resource is not None:
        peak_kb = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        logger.info("Startup peak memory: %.1f MB", peak_kb / 1024)
    else:
        logger.info("Startup peak memory: unavailable on this platform")
    yield


app = FastAPI(title="Jyotish Dashboard API", version="1.0", docs_url="/docs", openapi_url="/openapi.json", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=ALLOWED_ORIGINS, allow_credentials=True, allow_methods=["*"], allow_headers=["*"])


@app.get("/health")
def health_check() -> dict:
    return {"status": "ok"}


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
        result["remedies"] = {
            "planets": planet_remedies(result),
            "doshas": dosha_remedies(result),
        }
        return result
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.post("/api/chart")
def chart(request: ChartRequest) -> dict:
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
def forecast_monthly(request: MonthlyForecastRequest) -> dict:
    result = _build_full_chart(request)
    try:
        start = date.fromisoformat(request.start) if request.start else None
        return forecast_life_areas(result, start=start, months=request.months)
    except Exception as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.post("/api/forecast/daily")
def forecast_daily(request: DailyForecastRequest) -> dict:
    result = _build_full_chart(request)
    try:
        target = date.fromisoformat(request.target_date) if request.target_date else date.today()
        return daily_report(target, request.latitude, request.longitude, _moon_longitude(result), request.ayanamsa, request.node_type)
    except Exception as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.post("/api/forecast/sade-sati")
def forecast_sade_sati(request: SadeSatiRequest) -> dict:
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
