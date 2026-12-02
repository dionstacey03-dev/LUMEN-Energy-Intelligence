from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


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
