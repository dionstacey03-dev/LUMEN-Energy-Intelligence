from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_env: str = "development"
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
allowed_origins = [
    origin.strip()
    for origin in settings.cors_origins.split(",")
    if origin.strip()
]

app = FastAPI(
    title="LUMEN Energy Intelligence API",
    version="0.1.0",
    description="Starter API. Summary values are demo data, not live meter telemetry.",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["GET"],
    allow_headers=["*"],
)


@app.get("/health", tags=["system"])
def health() -> dict[str, str]:
    return {"status": "ok", "app": "LUMEN", "environment": settings.app_env}


@app.get("/api/v1/energy/summary", tags=["energy"])
def energy_summary() -> dict[str, float | str]:
    return {
        "today_kwh": 18.4,
        "month_kwh": 426.8,
        "estimated_cost": 12450,
        "change_percent": -8.2,
        "source": "DEMO DATA",
    }
