from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi import HTTPException
from fastapi.security import HTTPAuthorizationCredentials

from backend.app.core import security
from backend.app.core.security import (
    create_user_storage_client,
    get_current_user,
    get_user_storage_client,
    verify_supabase_token,
)


class FakeAuth:
    def __init__(self, user=None, error=None):
        self.user = user
        self.error = error

    def get_user(self, jwt):
        if self.error:
            raise self.error

        return SimpleNamespace(user=self.user)


class FakeSupabaseClient:
    def __init__(self, auth):
        self.auth = auth


def test_missing_credentials_are_rejected():
    with pytest.raises(HTTPException) as error:
        get_current_user(None)

    assert error.value.status_code == 401


def test_invalid_token_is_rejected():
    client = FakeSupabaseClient(
        FakeAuth(error=ValueError("Invalid token"))
    )

    with pytest.raises(HTTPException) as error:
        verify_supabase_token("invalid-token", client)

    assert error.value.status_code == 401


def test_valid_token_returns_authenticated_user():
    user_id = uuid4()

    user = SimpleNamespace(
        id=user_id,
        email="user@example.com",
        user_metadata={"display_name": "Test User"},
    )

    client = FakeSupabaseClient(FakeAuth(user=user))

    authenticated_user = verify_supabase_token("valid-token", client)

    assert authenticated_user.id == user_id
    assert authenticated_user.email == "user@example.com"
    assert authenticated_user.user_metadata["display_name"] == "Test User"


def test_missing_supabase_user_is_rejected():
    client = FakeSupabaseClient(FakeAuth(user=None))

    with pytest.raises(HTTPException) as error:
        verify_supabase_token("valid-token", client)

    assert error.value.status_code == 401


def test_storage_client_uses_users_access_token(monkeypatch):
    captured = {}

    settings = SimpleNamespace(
        supabase_url="https://example.supabase.co",
        supabase_anon_key=SimpleNamespace(
            get_secret_value=lambda: "test-anon-key"
        ),
    )

    def fake_create_client(url, key, options=None):
        captured["url"] = url
        captured["key"] = key
        captured["options"] = options
        return "fake-storage-client"

    monkeypatch.setattr(security, "get_settings", lambda: settings)
    monkeypatch.setattr(security, "create_client", fake_create_client)

    result = create_user_storage_client("user-access-token")

    assert result == "fake-storage-client"
    assert captured["url"] == "https://example.supabase.co"
    assert captured["key"] == "test-anon-key"
    assert captured["options"].headers == {
        "Authorization": "Bearer user-access-token"
    }
    assert captured["options"].auto_refresh_token is False
    assert captured["options"].persist_session is False


def test_storage_client_requires_supabase_configuration(monkeypatch):
    settings = SimpleNamespace(
        supabase_url=None,
        supabase_anon_key=None,
    )

    monkeypatch.setattr(security, "get_settings", lambda: settings)

    with pytest.raises(HTTPException) as error:
        create_user_storage_client("user-access-token")

    assert error.value.status_code == 503


def test_storage_client_rejects_empty_access_token(monkeypatch):
    settings = SimpleNamespace(
        supabase_url="https://example.supabase.co",
        supabase_anon_key=SimpleNamespace(
            get_secret_value=lambda: "test-anon-key"
        ),
    )

    monkeypatch.setattr(security, "get_settings", lambda: settings)

    with pytest.raises(HTTPException) as error:
        create_user_storage_client("")

    assert error.value.status_code == 401


def test_storage_dependency_requires_credentials():
    with pytest.raises(HTTPException) as error:
        get_user_storage_client(
            credentials=None,
            _=None,
        )

    assert error.value.status_code == 401


def test_storage_dependency_uses_verified_request_token(monkeypatch):
    captured = {}

    def fake_create_user_storage_client(token):
        captured["token"] = token
        return "user-storage-client"

    monkeypatch.setattr(
        security,
        "create_user_storage_client",
        fake_create_user_storage_client,
    )

    credentials = HTTPAuthorizationCredentials(
        scheme="Bearer",
        credentials="verified-user-token",
    )

    result = get_user_storage_client(
        credentials=credentials,
        _=SimpleNamespace(id=uuid4()),
    )

    assert result == "user-storage-client"
    assert captured["token"] == "verified-user-token"