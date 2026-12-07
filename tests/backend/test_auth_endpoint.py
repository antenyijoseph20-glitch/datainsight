from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.app.core import security
from backend.app.core.security import get_current_user
from backend.app.database.session import get_db
from backend.app.main import app
from backend.app.models import Base, UserProfile
from backend.app.schemas.auth import AuthenticatedUser


@pytest.fixture
def test_client():
    engine = create_engine(
        "sqlite+pysqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    Base.metadata.create_all(engine)

    test_session_factory = sessionmaker(
        bind=engine,
        autoflush=False,
        expire_on_commit=False,
    )

    def override_get_db():
        with test_session_factory() as db:
            yield db

    app.dependency_overrides[get_db] = override_get_db

    try:
        with TestClient(app) as client:
            yield client, test_session_factory
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


def test_auth_me_requires_authentication(test_client):
    client, _ = test_client

    response = client.get("/api/v1/auth/me")

    assert response.status_code == 401


def test_auth_me_returns_user_and_creates_profile(test_client):
    client, session_factory = test_client
    user_id = uuid4()

    authenticated_user = AuthenticatedUser(
        id=user_id,
        email="user@example.com",
        user_metadata={"display_name": "Test User"},
    )

    app.dependency_overrides[get_current_user] = (
        lambda: authenticated_user
    )

    try:
        response = client.get("/api/v1/auth/me")

        assert response.status_code == 200, response.text
        assert response.json() == {
            "id": str(user_id),
            "email": "user@example.com",
            "user_metadata": {"display_name": "Test User"},
        }

        with session_factory() as db:
            profile = db.get(UserProfile, user_id)

            assert profile is not None
            assert profile.email == "user@example.com"
            assert profile.display_name == "Test User"

    finally:
        app.dependency_overrides.pop(get_current_user, None)


def test_auth_me_rejects_invalid_supabase_token(
    test_client,
    monkeypatch,
):
    client, _ = test_client

    class FakeAuth:
        def get_user(self, token):
            raise ValueError("Invalid token")

    fake_client = SimpleNamespace(auth=FakeAuth())

    monkeypatch.setattr(
        security,
        "get_supabase_client",
        lambda: fake_client,
    )

    response = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": "Bearer invalid-token"},
    )

    assert response.status_code == 401


def test_auth_me_returns_error_when_profile_sync_fails(
    test_client,
    monkeypatch,
):
    client, _ = test_client

    authenticated_user = AuthenticatedUser(
        id=uuid4(),
        email="user@example.com",
        user_metadata={},
    )

    app.dependency_overrides[get_current_user] = (
        lambda: authenticated_user
    )

    def fail_profile_sync(db, user):
        raise HTTPException(
            status_code=503,
            detail="Unable to synchronize the application user profile.",
        )

    monkeypatch.setattr(
        "backend.app.api.v1.endpoints.auth.sync_user_profile",
        fail_profile_sync,
    )

    try:
        response = client.get("/api/v1/auth/me")

        assert response.status_code == 503
        assert response.json()["detail"] == (
            "Unable to synchronize the application user profile."
        )
    finally:
        app.dependency_overrides.pop(get_current_user, None)
