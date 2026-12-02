from datetime import datetime, timezone
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import EnergyReading, Meter
from app.schemas import EnergyReadingPage


class Settings(BaseSettings):
    app_env: str = "development"
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
allowed_origins = [
    origin.strip()
    for origin in settings.cors_origins.split(",")
    if origin.strip()
]

app = FastAPI(
    title="LUMEN Energy Intelligence API",
    version="0.2.0",
    description="Energy analytics API. Demo summary values are illustrative; reading history is database-backed.",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["GET"],
    allow_headers=["*"],
)


@app.get("/health", tags=["system"])
def health() -> dict[str, str]:
    return {"status": "ok", "app": "LUMEN", "environment": settings.app_env}


@app.get("/api/v1/energy/summary", tags=["energy"])
def energy_summary() -> dict[str, float | str]:
    return {
        "today_kwh": 18.4,
        "month_kwh": 426.8,
        "estimated_cost": 12450,
        "change_percent": -8.2,
        "source": "DEMO DATA",
    }


@app.get(
    "/api/v1/energy/readings",
    response_model=EnergyReadingPage,
    tags=["energy"],
    summary="Read persisted energy history for a meter",
)
def list_energy_readings(
    meter_id: Annotated[str, Query(min_length=1, max_length=36)],
    db: Annotated[Session, Depends(get_db)],
    start: datetime | None = None,
    end: datetime | None = None,
    limit: Annotated[int, Query(ge=1, le=1000)] = 100,
) -> EnergyReadingPage:
    if start and end and start > end:
        raise HTTPException(status_code=422, detail="start must be before or equal to end")

    meter = db.get(Meter, meter_id)
    if meter is None:
        raise HTTPException(status_code=404, detail="Meter not found")

    statement = select(EnergyReading).where(EnergyReading.meter_id == meter_id)
    if start is not None:
        if start.tzinfo is None:
            start = start.replace(tzinfo=timezone.utc)
        statement = statement.where(EnergyReading.recorded_at >= start)
    if end is not None:
        if end.tzinfo is None:
            end = end.replace(tzinfo=timezone.utc)
        statement = statement.where(EnergyReading.recorded_at <= end)

    statement = statement.order_by(EnergyReading.recorded_at.asc()).limit(limit)
    readings = list(db.scalars(statement).all())
    return EnergyReadingPage(
        items=readings,
        count=len(readings),
        meter_id=meter_id,
        unit=meter.unit,
    )
