from functools import lru_cache

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from supabase import Client, create_client
from supabase.lib.client_options import SyncClientOptions

from backend.app.core.config import get_settings
from backend.app.schemas.auth import AuthenticatedUser


bearer_scheme = HTTPBearer(auto_error=False)


def unauthorized_error() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired authentication credentials.",
        headers={"WWW-Authenticate": "Bearer"},
    )


@lru_cache
def get_supabase_client() -> Client:
    """Return the shared client used to verify Supabase access tokens."""

    settings = get_settings()

    if not settings.supabase_url or not settings.supabase_anon_key:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Authentication service is not configured.",
        )

    return create_client(
        settings.supabase_url,
        settings.supabase_anon_key.get_secret_value(),
    )


def verify_supabase_token(
    token: str,
    client: Client,
) -> AuthenticatedUser:
    """Verify an access token with Supabase Auth."""

    try:
        response = client.auth.get_user(token)
        user = response.user if response else None

        if user is None:
            raise unauthorized_error()

        return AuthenticatedUser(
            id=user.id,
            email=user.email,
            user_metadata=user.user_metadata or {},
        )

    except HTTPException:
        raise
    except Exception:
        raise unauthorized_error()


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> AuthenticatedUser:
    """Resolve the authenticated user from the request bearer token."""

    if credentials is None:
        raise unauthorized_error()

    client = get_supabase_client()

    return verify_supabase_token(credentials.credentials, client)


def create_user_storage_client(access_token: str) -> Client:
    """Create a Supabase client scoped to one user's access token."""

    settings = get_settings()

    if not settings.supabase_url or not settings.supabase_anon_key:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Storage service is not configured.",
        )

    if not access_token or not access_token.strip():
        raise unauthorized_error()

    options = SyncClientOptions(
        headers={
            "Authorization": f"Bearer {access_token}",
        },
        auto_refresh_token=False,
        persist_session=False,
    )

    return create_client(
        settings.supabase_url,
        settings.supabase_anon_key.get_secret_value(),
        options=options,
    )


def get_user_storage_client(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    _: AuthenticatedUser = Depends(get_current_user),
) -> Client:
    """Return a Storage client after verifying the request's user token."""

    if credentials is None:
        raise unauthorized_error()

    return create_user_storage_client(credentials.credentials)
