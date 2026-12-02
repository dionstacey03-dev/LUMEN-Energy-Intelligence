from sqlalchemy import text
from sqlalchemy.orm import Session

from app.database import create_engine_from_url, create_session_factory, normalize_database_url


def test_normalizes_common_postgres_connection_urls():
    assert normalize_database_url("postgres://user:pass@host/db") == "postgresql+psycopg://user:pass@host/db"
    assert normalize_database_url("postgresql://user:pass@host/db") == "postgresql+psycopg://user:pass@host/db"


def test_session_factory_can_open_and_close_a_session():
    engine = create_engine_from_url("sqlite:///:memory:")
    factory = create_session_factory(engine)

    with factory() as session:
        assert isinstance(session, Session)
        assert session.execute(text("SELECT 1")).scalar_one() == 1

    engine.dispose()
