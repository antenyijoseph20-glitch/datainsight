from collections.abc import Generator
from functools import lru_cache

from fastapi import HTTPException, status
from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker

from backend.app.core.config import get_settings


def normalize_database_url(database_url: str) -> str:
    """Normalize PostgreSQL URLs for the psycopg 3 driver."""

    if database_url.startswith("postgres://"):
        return database_url.replace(
            "postgres://",
            "postgresql+psycopg://",
            1,
        )

    if database_url.startswith("postgresql://"):
        return database_url.replace(
            "postgresql://",
            "postgresql+psycopg://",
            1,
        )

    return database_url


def create_database_engine(database_url: str) -> Engine:
    """Create a SQLAlchemy engine."""

    normalized_url = normalize_database_url(database_url)

    return create_engine(
        normalized_url,
        pool_pre_ping=True,
    )


@lru_cache
def get_engine() -> Engine:
    """Return the cached application database engine."""

    database_url = get_settings().database_url

    if database_url is None:
        raise RuntimeError("DATABASE_URL is not configured.")

    return create_database_engine(database_url.get_secret_value())


@lru_cache
def get_session_factory() -> sessionmaker[Session]:
    """Return the cached database session factory."""

    return sessionmaker(
        bind=get_engine(),
        autoflush=False,
        expire_on_commit=False,
    )


def get_db() -> Generator[Session, None, None]:
    """Provide a database session for an API request."""

    try:
        session = get_session_factory()()
    except RuntimeError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database service is not configured.",
        ) from exc

    try:
        yield session
    finally:
        session.close()
