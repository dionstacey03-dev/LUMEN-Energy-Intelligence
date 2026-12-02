# LUMEN — Smart Energy Intelligence
**Tagline:** Understand your energy. Use it smarter.

Responsive energy dashboard starter using React + TypeScript + Vite and FastAPI. Without a configured database, KPI values are clearly labelled demo data. The trend and category charts remain sample visuals until connected to reading history.

## Run locally (Windows PowerShell)
Backend:
```powershell
cd backend
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload
```
API docs: http://127.0.0.1:8000/docs

Frontend (second terminal):
```powershell
cd frontend
npm install
npm run dev
```

## Persistent data foundation

The backend now includes SQLAlchemy models for sites, electricity meters and energy readings, plus an optional PostgreSQL/Neon session factory. The summary endpoint uses stored readings when PostgreSQL and `DEFAULT_SITE_ID` are configured, and falls back to clearly labelled demo values when persistence is unavailable or the site scope is not configured. The daily chart now uses the read-only `GET /api/v1/energy/dashboard/history?days=7` aggregate endpoint when the database is configured. It returns daily totals for `DEFAULT_SITE_ID` only and does not expose the ingestion key. This endpoint is intentionally a dashboard read endpoint; until user authentication and site authorization are implemented, only use it with non-sensitive/demo site data. The category chart remains illustrative because ordinary meter readings do not identify appliance categories.

To prepare a PostgreSQL or Neon database:
1. Copy `backend/.env.example` to `backend/.env` and set `DATABASE_URL` to your private connection string.
2. Run `backend/migrations/001_initial_energy_schema.sql` in your database SQL editor.
3. Keep the connection string private; never commit `.env`.
4. Configure `INGESTION_API_KEY` with a strong random secret before enabling reading ingestion or history access. Generate one with `python -c "import secrets; print(secrets.token_urlsafe(32))"`.
5. The site timezone is used for reporting periods by default. Optionally set `REPORTING_TIMEZONE` to override it globally. Uncomment `ENERGY_RATE_LKR_PER_KWH` only with a verified flat rate; leave it commented to disable cost estimates.
6. Start the backend and provision a site and meter using the protected setup endpoints below. Put the returned site ID in `DEFAULT_SITE_ID` in `.env`, then restart the backend.

Provisioning (replace the example key and copy the returned IDs):
```powershell
$headers = @{ "X-Ingestion-Key" = "YOUR_LONG_INGESTION_KEY" }
$site = Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/api/v1/sites -Headers $headers -ContentType "application/json" -Body '{"name":"Home","timezone":"Asia/Colombo"}'
$site.id
$meter = Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/api/v1/meters -Headers $headers -ContentType "application/json" -Body (@{site_id=$site.id;label="Main meter"} | ConvertTo-Json)
$meter.id
$reading = Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/api/v1/energy/readings -Headers $headers -ContentType "application/json" -Body (@{meter_id=$meter.id;recorded_at=(Get-Date).ToUniversalTime().ToString("o");value_kwh="1.2500";source="manual";ingestion_key=[guid]::NewGuid().ToString()} | ConvertTo-Json)
$reading
```

Set `DEFAULT_SITE_ID` to the returned `$site.id`. Restart FastAPI so the dashboard summary is scoped to this site.

The schema enforces non-negative readings, unique meter labels within a site, and duplicate-ingestion protection through a required idempotency key. The ingestion and history endpoints require the `X-Ingestion-Key` header and reject requests if the key is missing or incorrect. Ingestion requires a timezone-aware timestamp, non-negative kWh value and unique idempotency key. Repeating the same key and payload is safe; reusing a key for different data returns a conflict. Reading history supports meter ID, optional start/end timestamps and a bounded result limit. The dashboard summary is scoped by `DEFAULT_SITE_ID` and compares month-to-date against the same elapsed period in the prior month. The optional flat rate is only a simple estimate, not a utility tariff calculation. This is service-level API-key protection, not user authentication or site-level authorization; do not expose real customer data publicly until those controls are added.

## Starter scope
- Energy overview UI with demo KPIs and trend/category visualizations
- FastAPI health and demo/database-backed summary endpoint
- API-key-protected site/meter provisioning: `POST /api/v1/sites` and `POST /api/v1/meters`
- API-key-protected `POST /api/v1/energy/readings` for idempotent ingestion
- API-key-protected `GET /api/v1/energy/readings?meter_id=...` with date filters and bounded results
- Site-scoped database summary for today and month-to-date using configured reporting timezone
- Optional flat-rate LKR cost estimate; no cost estimate without a configured rate
- Responsive claymorphism dashboard with light/dark theme and scroll reveal

## Roadmap
- Choose data source: manual readings, supported smart meter/IoT, or simulated telemetry
- PostgreSQL schema for sites, meters and readings
- User authentication and site-level authorization (required before public deployment)
- Real tariff engine for applicable utility/tiered tariff rules (current estimate is only an optional flat rate)
- Real historical charts, filters and alerts
- Tests, deployment and portfolio case study

Never present sample data as live telemetry. Keep secrets in environment variables and disclose device-data collection clearly.
