from calendar import monthrange
from datetime import date, datetime, time, timezone
from decimal import Decimal
from hmac import compare_digest
from typing import Annotated
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from fastapi import Depends, FastAPI, Header, HTTPException, Query, Response
from fastapi.middleware.cors import CORSMiddleware
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db, get_optional_db
from app.models import EnergyReading, Meter, Site
from app.schemas import (
    EnergyReadingIn,
    MeterCreate,
    MeterOut,
    SiteCreate,
    SiteOut,
    EnergyReadingIngestResult,
    EnergyReadingPage,
)


class Settings(BaseSettings):
    app_env: str = "development"
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    ingestion_api_key: str | None = None
    default_site_id: str | None = None
    reporting_timezone: str | None = None
    energy_rate_lkr_per_kwh: Decimal | None = Field(default=None, ge=0)
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
allowed_origins = [
    origin.strip()
    for origin in settings.cors_origins.split(",")
    if origin.strip()
]

app = FastAPI(
    title="LUMEN Energy Intelligence API",
    version="0.3.0",
    description="Energy analytics API. Demo summary values are illustrative; configured readings are database-backed.",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type", "X-Ingestion-Key"],
)


def require_ingestion_key(
    supplied_key: Annotated[str | None, Header(alias="X-Ingestion-Key")] = None,
) -> None:
    expected_key = (settings.ingestion_api_key or "").strip()
    if len(expected_key) < 32 or expected_key.lower().startswith("replace-"):
        raise HTTPException(
            status_code=503,
            detail="Reading access is disabled. Configure a strong INGESTION_API_KEY (at least 32 characters).",
        )
    if supplied_key is None or not compare_digest(supplied_key, expected_key):
        raise HTTPException(status_code=401, detail="Invalid or missing ingestion API key")


def _reading_result(reading: EnergyReading, duplicate: bool) -> EnergyReadingIngestResult:
    return EnergyReadingIngestResult(
        id=reading.id,
        meter_id=reading.meter_id,
        recorded_at=reading.recorded_at,
        value_kwh=reading.value_kwh,
        source=reading.source,
        duplicate=duplicate,
    )


def _same_reading(existing: EnergyReading, incoming: EnergyReadingIn) -> bool:
    existing_time = existing.recorded_at
    if existing_time.tzinfo is None:
        existing_time = existing_time.replace(tzinfo=timezone.utc)
    incoming_time = incoming.recorded_at.astimezone(timezone.utc)
    return (
        existing.meter_id == incoming.meter_id
        and existing_time.astimezone(timezone.utc) == incoming_time
        and existing.value_kwh == incoming.value_kwh
        and existing.source == incoming.source
    )


def _sum_between(db: Session, start: datetime, end: datetime, site_id: str) -> Decimal:
    value = db.scalar(
        select(func.coalesce(func.sum(EnergyReading.value_kwh), 0))
        .join(Meter, Meter.id == EnergyReading.meter_id)
        .where(
            Meter.site_id == site_id,
            EnergyReading.recorded_at >= start,
            EnergyReading.recorded_at < end,
        )
    )
    return Decimal(str(value or 0))


@app.get("/health", tags=["system"])
def health() -> dict[str, str]:
    return {"status": "ok", "app": "LUMEN", "environment": settings.app_env}


@app.post("/api/v1/sites", response_model=SiteOut, status_code=201, tags=["setup"])
def create_site(
    payload: SiteCreate,
    db: Annotated[Session, Depends(get_db)],
    _authorized: Annotated[None, Depends(require_ingestion_key)],
) -> SiteOut:
    site = Site(name=payload.name.strip(), timezone=payload.timezone)
    if not site.name:
        raise HTTPException(status_code=422, detail="Site name cannot be blank")
    db.add(site)
    db.commit()
    db.refresh(site)
    return SiteOut(id=site.id, name=site.name, timezone=site.timezone)


@app.post("/api/v1/meters", response_model=MeterOut, status_code=201, tags=["setup"])
def create_meter(
    payload: MeterCreate,
    db: Annotated[Session, Depends(get_db)],
    _authorized: Annotated[None, Depends(require_ingestion_key)],
) -> MeterOut:
    if db.get(Site, payload.site_id) is None:
        raise HTTPException(status_code=404, detail="Site not found")
    meter = Meter(
        site_id=payload.site_id,
        label=payload.label.strip(),
        meter_type=payload.meter_type.strip(),
        unit=payload.unit.strip(),
    )
    if not meter.label or not meter.meter_type or not meter.unit:
        raise HTTPException(status_code=422, detail="Meter label, type and unit cannot be blank")
    db.add(meter)
    try:
        db.commit()
        db.refresh(meter)
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Meter label already exists for this site") from exc
    return MeterOut(
        id=meter.id,
        site_id=meter.site_id,
        label=meter.label,
        meter_type=meter.meter_type,
        unit=meter.unit,
        is_active=meter.is_active,
    )


@app.get("/api/v1/energy/summary", tags=["energy"])
def energy_summary(
    db: Annotated[Session | None, Depends(get_optional_db)],
) -> dict[str, float | str | bool | None]:
    if db is None:
        return {
            "today_kwh": 18.4,
            "month_kwh": 426.8,
            "estimated_cost": 12450,
            "cost_estimate_available": True,
            "change_percent": -8.2,
            "source": "DEMO DATA",
        }

    if not settings.default_site_id:
        raise HTTPException(
            status_code=503,
            detail="Database summary requires DEFAULT_SITE_ID to scope readings to one site.",
        )
    site = db.get(Site, settings.default_site_id)
    if site is None:
        raise HTTPException(status_code=503, detail="DEFAULT_SITE_ID does not match an existing site")

    try:
        zone = ZoneInfo(settings.reporting_timezone or site.timezone)
    except ZoneInfoNotFoundError as exc:
        raise HTTPException(status_code=500, detail="Invalid REPORTING_TIMEZONE setting") from exc

    now_local = datetime.now(zone)
    today_start = datetime.combine(now_local.date(), time.min, tzinfo=zone).astimezone(timezone.utc)
    month_start_date = now_local.date().replace(day=1)
    month_start = datetime.combine(month_start_date, time.min, tzinfo=zone).astimezone(timezone.utc)
    previous_month_date = (
        date(month_start_date.year - 1, 12, 1)
        if month_start_date.month == 1
        else date(month_start_date.year, month_start_date.month - 1, 1)
    )
    previous_month_start = datetime.combine(previous_month_date, time.min, tzinfo=zone).astimezone(timezone.utc)

    now_utc = now_local.astimezone(timezone.utc)
    today_kwh = _sum_between(db, today_start, now_utc, settings.default_site_id)
    month_kwh = _sum_between(db, month_start, now_utc, settings.default_site_id)
    previous_day = min(
        now_local.day,
        monthrange(previous_month_date.year, previous_month_date.month)[1],
    )
    previous_period_end = datetime.combine(
        previous_month_date.replace(day=previous_day),
        now_local.timetz(),
    ).astimezone(timezone.utc)
    previous_month_kwh = _sum_between(db, previous_month_start, previous_period_end, settings.default_site_id)
    change_percent = (
        float((month_kwh - previous_month_kwh) / previous_month_kwh * 100)
        if previous_month_kwh > 0
        else 0.0
    )
    rate = settings.energy_rate_lkr_per_kwh
    estimated_cost = float((month_kwh * rate).quantize(Decimal("0.01"))) if rate is not None else None

    return {
        "today_kwh": float(today_kwh),
        "month_kwh": float(month_kwh),
        "estimated_cost": estimated_cost,
        "cost_estimate_available": rate is not None,
        "change_percent": round(change_percent, 1),
        "source": "DATABASE",
    }


@app.get("/api/v1/energy/dashboard/history", tags=["energy"], summary="Read site-scoped daily energy totals for the dashboard")
def dashboard_energy_history(
    db: Annotated[Session | None, Depends(get_optional_db)],
    days: Annotated[int, Query(ge=1, le=31)] = 7,
) -> dict[str, object]:
    """Return daily aggregate readings for the configured site; no ingestion secret is exposed."""
    if db is None:
        raise HTTPException(status_code=503, detail="Historical readings require a configured database")
    if not settings.default_site_id:
        raise HTTPException(status_code=503, detail="Dashboard history requires DEFAULT_SITE_ID")
    site = db.get(Site, settings.default_site_id)
    if site is None:
        raise HTTPException(status_code=503, detail="DEFAULT_SITE_ID does not match an existing site")

    try:
        zone = ZoneInfo(settings.reporting_timezone or site.timezone)
    except ZoneInfoNotFoundError as exc:
        raise HTTPException(status_code=500, detail="Invalid REPORTING_TIMEZONE setting") from exc

    today = datetime.now(zone).date()
    first_day = today - __import__("datetime").timedelta(days=days - 1)
    start = datetime.combine(first_day, time.min, tzinfo=zone).astimezone(timezone.utc)
    end = datetime.combine(today + __import__("datetime").timedelta(days=1), time.min, tzinfo=zone).astimezone(timezone.utc)

    rows = db.execute(
        select(EnergyReading.recorded_at, EnergyReading.value_kwh)
        .join(Meter, Meter.id == EnergyReading.meter_id)
        .where(
            Meter.site_id == site.id,
            Meter.is_active.is_(True),
            EnergyReading.recorded_at >= start,
            EnergyReading.recorded_at < end,
        )
        .order_by(EnergyReading.recorded_at.asc())
    ).all()

    totals: dict[date, Decimal] = {}
    for recorded_at, value_kwh in rows:
        if recorded_at.tzinfo is None:
            recorded_at = recorded_at.replace(tzinfo=timezone.utc)
        local_day = recorded_at.astimezone(zone).date()
        totals[local_day] = totals.get(local_day, Decimal("0")) + Decimal(str(value_kwh))

    items = [
        {"date": (first_day + __import__("datetime").timedelta(days=index)).isoformat(),
         "kwh": float(totals.get(first_day + __import__("datetime").timedelta(days=index), Decimal("0")))}
        for index in range(days)
    ]
    return {"items": items, "days": days, "site_id": site.id, "source": "DATABASE"}


@app.post(
    "/api/v1/energy/readings",
    response_model=EnergyReadingIngestResult,
    status_code=201,
    tags=["energy"],
    summary="Submit a meter reading using a protected ingestion key",
)
def ingest_energy_reading(
    payload: EnergyReadingIn,
    response: Response,
    db: Annotated[Session, Depends(get_db)],
    _authorized: Annotated[None, Depends(require_ingestion_key)],
) -> EnergyReadingIngestResult:
    meter = db.get(Meter, payload.meter_id)
    if meter is None:
        raise HTTPException(status_code=404, detail="Meter not found")
    if not meter.is_active:
        raise HTTPException(status_code=409, detail="Meter is inactive")

    existing_key = db.scalar(
        select(EnergyReading).where(EnergyReading.ingestion_key == payload.ingestion_key)
    )
    if existing_key is not None:
        if _same_reading(existing_key, payload):
            response.status_code = 200
            return _reading_result(existing_key, duplicate=True)
        raise HTTPException(status_code=409, detail="ingestion_key already belongs to a different reading")

    reading = EnergyReading(
        meter_id=payload.meter_id,
        recorded_at=payload.recorded_at.astimezone(timezone.utc),
        value_kwh=payload.value_kwh,
        source=payload.source,
        ingestion_key=payload.ingestion_key,
    )
    db.add(reading)
    try:
        db.commit()
        db.refresh(reading)
    except IntegrityError as exc:
        db.rollback()
        existing_key = db.scalar(
            select(EnergyReading).where(EnergyReading.ingestion_key == payload.ingestion_key)
        )
        if existing_key is not None and _same_reading(existing_key, payload):
            response.status_code = 200
            return _reading_result(existing_key, duplicate=True)
        timestamp_reading = db.scalar(
            select(EnergyReading).where(
                EnergyReading.meter_id == payload.meter_id,
                EnergyReading.recorded_at == payload.recorded_at.astimezone(timezone.utc),
            )
        )
        if timestamp_reading is not None:
            raise HTTPException(
                status_code=409,
                detail="A reading already exists for this meter and timestamp",
            ) from exc
        raise HTTPException(status_code=409, detail="Reading conflicts with an existing record") from exc

    return _reading_result(reading, duplicate=False)


@app.get(
    "/api/v1/energy/readings",
    response_model=EnergyReadingPage,
    tags=["energy"],
    summary="Read persisted energy history for a meter",
)
def list_energy_readings(
    meter_id: Annotated[str, Query(min_length=1, max_length=36)],
    db: Annotated[Session, Depends(get_db)],
    _authorized: Annotated[None, Depends(require_ingestion_key)],
    start: datetime | None = None,
    end: datetime | None = None,
    limit: Annotated[int, Query(ge=1, le=1000)] = 100,
) -> EnergyReadingPage:
    if start is not None and start.tzinfo is None:
        start = start.replace(tzinfo=timezone.utc)
    if end is not None and end.tzinfo is None:
        end = end.replace(tzinfo=timezone.utc)
    if start and end and start > end:
        raise HTTPException(status_code=422, detail="start must be before or equal to end")

    meter = db.get(Meter, meter_id)
    if meter is None:
        raise HTTPException(status_code=404, detail="Meter not found")

    statement = select(EnergyReading).where(EnergyReading.meter_id == meter_id)
    if start is not None:
        statement = statement.where(EnergyReading.recorded_at >= start.astimezone(timezone.utc))
    if end is not None:
        statement = statement.where(EnergyReading.recorded_at <= end.astimezone(timezone.utc))

    statement = statement.order_by(EnergyReading.recorded_at.asc()).limit(limit)
    readings = list(db.scalars(statement).all())
    return EnergyReadingPage(
        items=readings,
        count=len(readings),
        meter_id=meter_id,
        unit=meter.unit,
    )
