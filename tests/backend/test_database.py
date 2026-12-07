from types import SimpleNamespace

import pytest
from fastapi import HTTPException
from sqlalchemy import text

from backend.app.database import session as database_session
from backend.app.database.session import (
    create_database_engine,
    get_db,
    get_engine,
    get_session_factory,
    normalize_database_url,
)


def test_normalize_postgres_url():
    url = "postgres://user:password@localhost:5432/datainsight"

    assert normalize_database_url(url) == (
        "postgresql+psycopg://user:password@localhost:5432/datainsight"
    )


def test_normalize_postgresql_url():
    url = "postgresql://user:password@localhost:5432/datainsight"

    assert normalize_database_url(url) == (
        "postgresql+psycopg://user:password@localhost:5432/datainsight"
    )


def test_sqlite_engine_connection():
    engine = create_database_engine("sqlite+pysqlite:///:memory:")

    try:
        with engine.connect() as connection:
            result = connection.execute(text("SELECT 1"))
            assert result.scalar_one() == 1
    finally:
        engine.dispose()


def test_database_dependency_without_configuration(monkeypatch):
    monkeypatch.setattr(
        database_session,
        "get_settings",
        lambda: SimpleNamespace(database_url=None),
    )

    get_session_factory.cache_clear()
    get_engine.cache_clear()

    try:
        generator = get_db()

        with pytest.raises(HTTPException) as error:
            next(generator)

        assert error.value.status_code == 503
        assert error.value.detail == "Database service is not configured."

    finally:
        get_session_factory.cache_clear()
        get_engine.cache_clear()
