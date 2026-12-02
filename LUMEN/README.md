# LUMEN — Smart Energy Intelligence
**Tagline:** Understand your energy. Use it smarter.

Responsive energy dashboard starter using React + TypeScript + Vite and FastAPI. **All readings and charts are demo data**, not live meter readings.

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

The backend now includes SQLAlchemy models for sites, electricity meters and energy readings, plus an optional PostgreSQL/Neon session factory. The starter API still returns clearly labelled demo summary values until the readings API is connected.

To prepare a PostgreSQL or Neon database:
1. Copy `backend/.env.example` to `backend/.env` and set `DATABASE_URL` to your private connection string.
2. Run `backend/migrations/001_initial_energy_schema.sql` in your database SQL editor.
3. Keep the connection string private; never commit `.env`.

The schema enforces non-negative readings, unique meter labels within a site, and duplicate-ingestion protection through an optional ingestion key. It does not yet include authentication or live meter ingestion.

## Starter scope
- Energy overview UI with demo KPIs and trend/category visualizations
- FastAPI health and summary endpoints
- Responsive dark glass dashboard

## Roadmap
- Choose data source: manual readings, supported smart meter/IoT, or simulated telemetry
- PostgreSQL schema for users, sites, meters, devices and readings
- Authentication and site-level access
- Validated, idempotent readings ingestion
- Configurable tariff/cost calculations (don't assume a universal tariff)
- Real historical charts, filters and alerts
- Tests, deployment and portfolio case study

Never present sample data as live telemetry. Keep secrets in environment variables and disclose device-data collection clearly.
