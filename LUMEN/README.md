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
