from datetime import datetime, timezone
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.pool import StaticPool
from sqlalchemy.orm import Session

from app.database import get_optional_db
from app.main import app, settings
from app.models import Base, EnergyReading, Meter, Site


@pytest.fixture
def summary_client(monkeypatch):
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    now = datetime.now(timezone.utc)
    with Session(engine) as session:
        site = Site(name="Summary site", timezone="Asia/Colombo")
        session.add(site)
        session.flush()
        meter = Meter(site_id=site.id, label="Summary meter", meter_type="electricity", unit="kWh")
        session.add(meter)
        session.flush()
        session.add(EnergyReading(
            meter_id=meter.id,
            recorded_at=now,
            value_kwh=Decimal("4.2500"),
            source="manual",
            ingestion_key="summary-test-current",
        ))
        other_site = Site(name="Other site", timezone="Asia/Colombo")
        session.add(other_site)
        session.flush()
        other_meter = Meter(site_id=other_site.id, label="Other meter", meter_type="electricity", unit="kWh")
        session.add(other_meter)
        session.flush()
        session.add(EnergyReading(
            meter_id=other_meter.id,
            recorded_at=now,
            value_kwh=Decimal("100.0000"),
            source="manual",
            ingestion_key="summary-test-other-site",
        ))
        session.commit()
        site_id = site.id

    def override_db():
        with Session(engine) as session:
            yield session

    app.dependency_overrides[get_optional_db] = override_db
    monkeypatch.setattr(settings, "default_site_id", site_id)
    monkeypatch.setattr(settings, "energy_rate_lkr_per_kwh", None)
    with TestClient(app) as client:
        yield client
    app.dependency_overrides.clear()
    engine.dispose()


def test_summary_uses_database_readings_and_does_not_invent_tariff(summary_client: TestClient):
    response = summary_client.get("/api/v1/energy/summary")

    assert response.status_code == 200
    body = response.json()
    assert body["source"] == "DATABASE"
    assert body["today_kwh"] == pytest.approx(4.25)
    assert body["month_kwh"] == pytest.approx(4.25)
    assert body["estimated_cost"] is None
    assert body["cost_estimate_available"] is False


def test_summary_calculates_cost_only_when_rate_is_configured(
    summary_client: TestClient,
    monkeypatch,
):
    monkeypatch.setattr(settings, "energy_rate_lkr_per_kwh", Decimal("50.00"))

    response = summary_client.get("/api/v1/energy/summary")

    assert response.status_code == 200
    assert response.json()["estimated_cost"] == pytest.approx(212.5)
    assert response.json()["cost_estimate_available"] is True


def test_summary_requires_site_scope_when_database_is_enabled(
    summary_client: TestClient,
    monkeypatch,
):
    monkeypatch.setattr(settings, "default_site_id", None)
    response = summary_client.get("/api/v1/energy/summary")
    assert response.status_code == 503


def test_dashboard_history_returns_site_scoped_daily_totals_without_ingestion_key(
    summary_client: TestClient,
):
    response = summary_client.get("/api/v1/energy/dashboard/history", params={"days": 7})

    assert response.status_code == 200
    body = response.json()
    assert body["source"] == "DATABASE"
    assert body["days"] == 7
    assert len(body["items"]) == 7
    # The fixture's 4.25 kWh reading belongs to the configured site; the
    # separate site's 100 kWh reading must never leak into this response.
    assert sum(item["kwh"] for item in body["items"]) == pytest.approx(4.25)


def test_dashboard_history_requires_configured_site_scope(
    summary_client: TestClient,
    monkeypatch,
):
    monkeypatch.setattr(settings, "default_site_id", None)
    response = summary_client.get("/api/v1/energy/dashboard/history")

    assert response.status_code == 503


def test_dashboard_history_rejects_out_of_range_days(summary_client: TestClient):
    response = summary_client.get("/api/v1/energy/dashboard/history", params={"days": 32})

    assert response.status_code == 422
