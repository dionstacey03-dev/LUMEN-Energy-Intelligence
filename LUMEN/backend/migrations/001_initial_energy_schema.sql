-- LUMEN initial persistent energy data schema.
-- Apply once to the configured PostgreSQL/Neon database.

CREATE TABLE IF NOT EXISTS sites (
    id VARCHAR(36) PRIMARY KEY,
    name VARCHAR(120) NOT NULL,
    timezone VARCHAR(64) NOT NULL DEFAULT 'Asia/Colombo',
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS meters (
    id VARCHAR(36) PRIMARY KEY,
    site_id VARCHAR(36) NOT NULL REFERENCES sites(id) ON DELETE CASCADE,
    label VARCHAR(120) NOT NULL,
    meter_type VARCHAR(40) NOT NULL DEFAULT 'electricity',
    unit VARCHAR(16) NOT NULL DEFAULT 'kWh',
    installed_at TIMESTAMPTZ,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT uq_meter_site_label UNIQUE (site_id, label)
);
CREATE INDEX IF NOT EXISTS ix_meters_site_id ON meters(site_id);

CREATE TABLE IF NOT EXISTS energy_readings (
    id VARCHAR(36) PRIMARY KEY,
    meter_id VARCHAR(36) NOT NULL REFERENCES meters(id) ON DELETE CASCADE,
    recorded_at TIMESTAMPTZ NOT NULL,
    value_kwh NUMERIC(12, 4) NOT NULL,
    source VARCHAR(40) NOT NULL DEFAULT 'manual',
    ingestion_key VARCHAR(160),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT ck_energy_reading_nonnegative CHECK (value_kwh >= 0),
    CONSTRAINT uq_reading_meter_timestamp UNIQUE (meter_id, recorded_at),
    CONSTRAINT uq_reading_ingestion_key UNIQUE (ingestion_key)
);
CREATE INDEX IF NOT EXISTS ix_readings_meter_recorded_at
    ON energy_readings(meter_id, recorded_at);
