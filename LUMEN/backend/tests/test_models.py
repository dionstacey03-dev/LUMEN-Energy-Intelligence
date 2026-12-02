from datetime import datetime, timezone
from decimal import Decimal
from uuid import uuid4

import pytest
from sqlalchemy import create_engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import Base, EnergyReading, Meter, Site


@pytest.fixture
def session():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    with Session(engine) as db:
        yield db
    engine.dispose()


def create_meter(session: Session) -> Meter:
    site = Site(name="Home", timezone="Asia/Colombo")
    session.add(site)
    session.flush()
    meter = Meter(site_id=site.id, label="Main meter", meter_type="electricity", unit="kWh")
    session.add(meter)
    session.flush()
    return meter


def test_meter_belongs_to_site_and_reading_has_timestamp(session: Session):
    meter = create_meter(session)
    reading = EnergyReading(
        meter_id=meter.id,
        recorded_at=datetime(2026, 12, 2, 10, 0, tzinfo=timezone.utc),
        value_kwh=Decimal("2.7500"),
        source="manual",
    )
    session.add(reading)
    session.commit()

    saved = session.query(EnergyReading).one()
    assert saved.meter.site.name == "Home"
    assert saved.value_kwh == Decimal("2.7500")
    assert saved.source == "manual"


def test_reading_rejects_negative_energy(session: Session):
    meter = create_meter(session)
    session.add(EnergyReading(
        meter_id=meter.id,
        recorded_at=datetime.now(timezone.utc),
        value_kwh=Decimal("-0.1"),
        source="manual",
    ))

    with pytest.raises(IntegrityError):
        session.commit()


def test_meter_label_is_unique_within_site(session: Session):
    site = Site(name="Home", timezone="Asia/Colombo")
    session.add(site)
    session.flush()
    session.add_all([
        Meter(site_id=site.id, label="Main meter", meter_type="electricity", unit="kWh"),
        Meter(site_id=site.id, label="Main meter", meter_type="electricity", unit="kWh"),
    ])

    with pytest.raises(IntegrityError):
        session.commit()
