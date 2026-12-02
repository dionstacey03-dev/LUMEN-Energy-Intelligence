from datetime import datetime
from decimal import Decimal
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import BaseModel, ConfigDict, Field, field_validator


class SiteCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    timezone: str = Field(default="Asia/Colombo", min_length=1, max_length=64)

    @field_validator("timezone")
    @classmethod
    def validate_timezone(cls, value: str) -> str:
        try:
            ZoneInfo(value)
        except (ZoneInfoNotFoundError, ValueError) as exc:
            raise ValueError("timezone must be a valid IANA timezone") from exc
        return value


class SiteOut(BaseModel):
    id: str
    name: str
    timezone: str


class MeterCreate(BaseModel):
    site_id: str = Field(min_length=1, max_length=36)
    label: str = Field(min_length=1, max_length=120)
    meter_type: str = Field(default="electricity", min_length=1, max_length=40)
    unit: str = Field(default="kWh", min_length=1, max_length=16)


class MeterOut(BaseModel):
    id: str
    site_id: str
    label: str
    meter_type: str
    unit: str
    is_active: bool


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
