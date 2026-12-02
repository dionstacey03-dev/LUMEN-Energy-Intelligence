from datetime import datetime, timezone
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.pool import StaticPool
from sqlalchemy.orm import Session

from app.database import get_db
from app.main import app
from app.models import Base, EnergyReading, Meter, Site


@pytest.fixture
def client(monkeypatch):
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        site = Site(name="Test home", timezone="Asia/Colombo")
        session.add(site)
        session.flush()
        meter = Meter(site_id=site.id, label="Main", meter_type="electricity", unit="kWh")
        session.add(meter)
        session.flush()
        session.add_all([
            EnergyReading(
                meter_id=meter.id,
                recorded_at=datetime(2026, 12, 1, 8, tzinfo=timezone.utc),
                value_kwh=Decimal("1.2500"),
                source="manual",
            ),
            EnergyReading(
                meter_id=meter.id,
                recorded_at=datetime(2026, 12, 2, 8, tzinfo=timezone.utc),
                value_kwh=Decimal("2.5000"),
                source="manual",
            ),
        ])
        session.commit()
        meter_id = meter.id

    def override_db():
        with Session(engine) as session:
            yield session

    app.dependency_overrides[get_db] = override_db
    from app.main import settings
    monkeypatch.setattr(settings, "ingestion_api_key", "test-secret-for-unit-tests-that-is-long-enough-123456")
    with TestClient(app) as test_client:
        test_client.meter_id = meter_id
        yield test_client
    app.dependency_overrides.clear()
    engine.dispose()


def test_readings_endpoint_requires_api_key(client: TestClient):
    response = client.get("/api/v1/energy/readings", params={"meter_id": client.meter_id})
    assert response.status_code == 401


def test_readings_endpoint_returns_meter_history_in_time_order(client: TestClient):
    response = client.get("/api/v1/energy/readings", headers={"X-Ingestion-Key": "test-secret-for-unit-tests-that-is-long-enough-123456"}, params={"meter_id": client.meter_id})

    assert response.status_code == 200
    body = response.json()
    assert body["meter_id"] == client.meter_id
    assert body["count"] == 2
    assert [float(item["value_kwh"]) for item in body["items"]] == [1.25, 2.5]


def test_readings_endpoint_applies_date_filter_and_limit(client: TestClient):
    response = client.get(
        "/api/v1/energy/readings",
        headers={"X-Ingestion-Key": "test-secret-for-unit-tests-that-is-long-enough-123456"},
        params={
            "meter_id": client.meter_id,
            "start": "2026-12-02T00:00:00Z",
            "limit": 1,
        },
    )

    assert response.status_code == 200
    assert response.json()["count"] == 1
    assert float(response.json()["items"][0]["value_kwh"]) == 2.5


def test_readings_endpoint_returns_404_for_unknown_meter(client: TestClient):
    response = client.get("/api/v1/energy/readings", headers={"X-Ingestion-Key": "test-secret-for-unit-tests-that-is-long-enough-123456"}, params={"meter_id": "missing-meter"})

    assert response.status_code == 404
    assert response.json()["detail"] == "Meter not found"


def test_readings_endpoint_rejects_reversed_date_range(client: TestClient):
    response = client.get(
        "/api/v1/energy/readings",
        headers={"X-Ingestion-Key": "test-secret-for-unit-tests-that-is-long-enough-123456"},
        params={
            "meter_id": client.meter_id,
            "start": "2026-12-03T00:00:00Z",
            "end": "2026-12-01T00:00:00Z",
        },
    )

    assert response.status_code == 422
