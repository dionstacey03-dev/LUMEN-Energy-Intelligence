from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class EnergyReadingIn(BaseModel):
    meter_id: str = Field(min_length=1, max_length=36)
    recorded_at: datetime
    value_kwh: Decimal = Field(ge=0, max_digits=12, decimal_places=4)
    source: str = Field(default="manual", min_length=1, max_length=40)
    ingestion_key: str = Field(min_length=1, max_length=160)

    @field_validator("recorded_at")
    @classmethod
    def timestamp_must_include_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("recorded_at must include a timezone")
        return value


class EnergyReadingOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    meter_id: str
    recorded_at: datetime
    value_kwh: Decimal
    source: str


class EnergyReadingPage(BaseModel):
    items: list[EnergyReadingOut]
    count: int
    meter_id: str
    unit: str = "kWh"


class EnergyReadingIngestResult(EnergyReadingOut):
    duplicate: bool = False
