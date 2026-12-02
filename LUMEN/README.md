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

The backend now includes SQLAlchemy models for sites, electricity meters and energy readings, plus an optional PostgreSQL/Neon session factory. The summary endpoint uses stored readings when PostgreSQL is configured, and falls back to clearly labelled demo values when persistence is unavailable. The trend/category charts are still sample visuals.

To prepare a PostgreSQL or Neon database:
1. Copy `backend/.env.example` to `backend/.env` and set `DATABASE_URL` to your private connection string.
2. Run `backend/migrations/001_initial_energy_schema.sql` in your database SQL editor.
3. Keep the connection string private; never commit `.env`.
4. Configure `INGESTION_API_KEY` with a strong random secret before enabling reading ingestion or history access. Generate one with `python -c "import secrets; print(secrets.token_urlsafe(32))"`.
5. Set `REPORTING_TIMEZONE=Asia/Colombo` (or your site's timezone). Optionally set `ENERGY_RATE_LKR_PER_KWH` to a verified flat rate; leave it blank to disable cost estimates.

The schema enforces non-negative readings, unique meter labels within a site, and duplicate-ingestion protection through an optional ingestion key. The ingestion and history endpoints require the `X-Ingestion-Key` header and reject requests if the key is missing or incorrect. Ingestion requires a timezone-aware timestamp, non-negative kWh value and unique idempotency key. Repeating the same key and payload is safe; reusing a key for different data returns a conflict. Reading history supports meter ID, optional start/end timestamps and a bounded result limit. This is service-level API-key protection, not user authentication or site-level authorization; do not expose real customer data publicly until those controls are added.

## Starter scope
- Energy overview UI with demo KPIs and trend/category visualizations
- FastAPI health and demo/database-backed summary endpoint
- API-key-protected `POST /api/v1/energy/readings` for idempotent ingestion
- API-key-protected `GET /api/v1/energy/readings?meter_id=...` with date filters and bounded results
- Database-backed daily/month-to-date summary using configured reporting timezone
- Optional flat-rate LKR cost estimate; no cost estimate without a configured rate
- Responsive claymorphism dashboard with light/dark theme and scroll reveal

## Roadmap
- Choose data source: manual readings, supported smart meter/IoT, or simulated telemetry
- PostgreSQL schema for sites, meters and readings
- Authentication and site-level access
- User authentication and site-level authorization (required before public deployment)
- Real tariff engine for applicable utility/tiered tariff rules (current estimate is only an optional flat rate)
- Real historical charts, filters and alerts
- Tests, deployment and portfolio case study

Never present sample data as live telemetry. Keep secrets in environment variables and disclose device-data collection clearly.
