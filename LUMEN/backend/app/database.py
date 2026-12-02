from collections.abc import Generator
import os

from fastapi import HTTPException
from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker


def normalize_database_url(url: str) -> str:
    """Normalize provider-style PostgreSQL URLs for the psycopg 3 driver."""
    if url.startswith("postgres://"):
        return "postgresql+psycopg://" + url.removeprefix("postgres://")
    if url.startswith("postgresql://"):
        return "postgresql+psycopg://" + url.removeprefix("postgresql://")
    return url


def create_engine_from_url(url: str) -> Engine:
    normalized = normalize_database_url(url)
    return create_engine(normalized, pool_pre_ping=True)


def create_session_factory(engine: Engine) -> sessionmaker[Session]:
    return sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


_database_url = os.getenv("DATABASE_URL", "").strip()
engine = create_engine_from_url(_database_url) if _database_url else None
SessionLocal = create_session_factory(engine) if engine is not None else None


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency; fail clearly when persistence is not configured."""
    if SessionLocal is None:
        raise HTTPException(
            status_code=503,
            detail="Database is not configured. Set DATABASE_URL to enable persistent data.",
        )
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()
