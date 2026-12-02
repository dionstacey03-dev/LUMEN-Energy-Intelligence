# LUMEN Energy Intelligence

**Understand your energy. Use it smarter.**

LUMEN is an early-stage energy dashboard starter built with React, TypeScript, Vite, and FastAPI. It currently demonstrates an energy overview using clearly labelled sample values; it does **not** connect to a live meter or provide real household billing.

## Project structure

```text
LUMEN/
  backend/       FastAPI service
  frontend/      React + TypeScript + Vite application
  docs/          Product brief and planning
```

## Run locally

### Backend (Python 3.13+)

```powershell
cd LUMEN/backend
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
uvicorn app.main:app --reload
```

API health: http://127.0.0.1:8000/health  
Interactive API docs: http://127.0.0.1:8000/docs

### Frontend (Node.js)

In a second terminal:

```powershell
cd LUMEN/frontend
npm install
Copy-Item .env.example .env
npm run dev
```

Open the Vite URL shown in the terminal (normally http://localhost:5173).

## Configuration

Backend settings are loaded from environment variables or `backend/.env`:

| Variable | Purpose | Default |
|---|---|---|
| `APP_ENV` | Runtime environment label | `development` |
| `CORS_ORIGINS` | Comma-separated allowed frontend origins | localhost Vite origins |

Frontend setting:

| Variable | Purpose | Default |
|---|---|---|
| `VITE_API_URL` | Base URL for the FastAPI service | `http://127.0.0.1:8000` |

Only expose public, non-secret configuration through `VITE_*` variables. Never put API keys or credentials in frontend environment variables.

## Current scope and limitations

- Responsive energy dashboard concept with sample KPIs and visualizations.
- FastAPI health check and sample energy summary endpoint.
- Frontend validates the summary payload and falls back to explicitly labelled demo values if the API is unavailable.
- No authentication, persistence, meter integration, device discovery, or verified tariff calculation yet.
- Chart and category breakdowns are illustrative sample visualizations.

See [the product brief](LUMEN/docs/PRODUCT_BRIEF.md) for the MVP direction.

## Development checks

Frontend production build:

```powershell
cd LUMEN/frontend
npm ci
npm run build
```

Backend smoke check:

```powershell
cd LUMEN/backend
python -m pip install -r requirements.txt
python -c "from app.main import app; print(app.title)"
```

## Data integrity

Never describe demo values as live telemetry. Before adding real readings, select and document a supported data source, data freshness rules, validation, user consent, and the applicable electricity tariff. Cost estimates must identify their tariff assumptions.

## Roadmap

1. Add tests and stable dependency lockfiles.
2. Design validated manual meter-reading ingestion and a persistence model.
3. Add configurable tariff inputs and reproducible cost calculations.
4. Add authentication and site-level authorization before storing personal energy data.
5. Integrate only documented, compatible meter or IoT protocols.
6. Deploy the API and frontend with restricted production CORS origins.
