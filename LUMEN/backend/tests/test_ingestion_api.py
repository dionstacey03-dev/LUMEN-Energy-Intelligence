from datetime import datetime, timezone
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.pool import StaticPool
from sqlalchemy.orm import Session

from app.database import get_db
from app.main import app, settings
from app.models import Base, EnergyReading, Meter, Site


@pytest.fixture
def ingest_client(monkeypatch):
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        site = Site(name="Test site", timezone="Asia/Colombo")
        session.add(site)
        session.flush()
        meter = Meter(site_id=site.id, label="Main", meter_type="electricity", unit="kWh")
        session.add(meter)
        session.commit()
        meter_id = meter.id

    def override_db():
        with Session(engine) as session:
            yield session

    app.dependency_overrides[get_db] = override_db
    monkeypatch.setattr(settings, "ingestion_api_key", "test-secret-for-unit-tests-that-is-long-enough-123456")
    with TestClient(app) as client:
        client.meter_id = meter_id
        yield client
    app.dependency_overrides.clear()
    engine.dispose()


def payload(client, **updates):
    data = {
        "meter_id": client.meter_id,
        "recorded_at": "2026-12-02T10:00:00Z",
        "value_kwh": "3.1250",
        "source": "manual",
        "ingestion_key": "source-device-001",
    }
    data.update(updates)
    return data


def test_ingestion_rejects_missing_api_key(ingest_client: TestClient):
    response = ingest_client.post("/api/v1/energy/readings", json=payload(ingest_client))
    assert response.status_code == 401


def test_ingestion_persists_reading_with_valid_key(ingest_client: TestClient):
    response = ingest_client.post(
        "/api/v1/energy/readings",
        headers={"X-Ingestion-Key": "test-secret-for-unit-tests-that-is-long-enough-123456"},
        json=payload(ingest_client),
    )
    assert response.status_code == 201
    assert response.json()["value_kwh"] == "3.1250"
    assert response.json()["duplicate"] is False


def test_ingestion_is_idempotent_for_same_key_and_payload(ingest_client: TestClient):
    headers = {"X-Ingestion-Key": "test-secret-for-unit-tests-that-is-long-enough-123456"}
    data = payload(ingest_client)
    first = ingest_client.post("/api/v1/energy/readings", headers=headers, json=data)
    second = ingest_client.post("/api/v1/energy/readings", headers=headers, json=data)

    assert first.status_code == 201
    assert second.status_code == 200
    assert second.json()["duplicate"] is True


def test_ingestion_rejects_reusing_key_for_different_reading(ingest_client: TestClient):
    headers = {"X-Ingestion-Key": "test-secret-for-unit-tests-that-is-long-enough-123456"}
    data = payload(ingest_client)
    ingest_client.post("/api/v1/energy/readings", headers=headers, json=data)
    conflict = ingest_client.post(
        "/api/v1/energy/readings",
        headers=headers,
        json=payload(ingest_client, value_kwh="8.0000"),
    )
    assert conflict.status_code == 409


def test_ingestion_rejects_negative_energy(ingest_client: TestClient):
    response = ingest_client.post(
        "/api/v1/energy/readings",
        headers={"X-Ingestion-Key": "test-secret-for-unit-tests-that-is-long-enough-123456"},
        json=payload(ingest_client, value_kwh="-0.5"),
    )
    assert response.status_code == 422


def test_ingestion_rejects_unknown_meter(ingest_client: TestClient):
    response = ingest_client.post(
        "/api/v1/energy/readings",
        headers={"X-Ingestion-Key": "test-secret-for-unit-tests-that-is-long-enough-123456"},
        json=payload(ingest_client, meter_id="unknown"),
    )
    assert response.status_code == 404

def test_ingestion_is_disabled_without_a_strong_configured_key(
    ingest_client: TestClient,
    monkeypatch,
):
    monkeypatch.setattr(settings, "ingestion_api_key", "replace-with-a-long-random-secret")
    response = ingest_client.post(
        "/api/v1/energy/readings",
        headers={"X-Ingestion-Key": "replace-with-a-long-random-secret"},
        json=payload(ingest_client),
    )
    assert response.status_code == 503


def test_site_and_meter_can_be_provisioned_with_ingestion_key(ingest_client: TestClient):
    headers = {"X-Ingestion-Key": "test-secret-for-unit-tests-that-is-long-enough-123456"}
    site_response = ingest_client.post(
        "/api/v1/sites",
        headers=headers,
        json={"name": "Garage", "timezone": "Asia/Colombo"},
    )
    assert site_response.status_code == 201
    site_id = site_response.json()["id"]

    meter_response = ingest_client.post(
        "/api/v1/meters",
        headers=headers,
        json={"site_id": site_id, "label": "Garage meter"},
    )
    assert meter_response.status_code == 201
    assert meter_response.json()["site_id"] == site_id
    assert meter_response.json()["unit"] == "kWh"
