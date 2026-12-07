from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session
from fastapi import HTTPException, status

from backend.app.models.user_profile import UserProfile
from backend.app.schemas.auth import AuthenticatedUser


def extract_display_name(user: AuthenticatedUser) -> str | None:
    """Extract a suitable display name from verified user metadata."""

    metadata = user.user_metadata

    for key in ("display_name", "full_name", "name"):
        value = metadata.get(key)

        if isinstance(value, str) and value.strip():
            return value.strip()[:120]

    return None


def sync_user_profile(
    db: Session,
    user: AuthenticatedUser,
) -> UserProfile:
    """Create or update the application profile for an authenticated user."""

    try:
        profile = db.get(UserProfile, user.id)

        if profile is None:
            profile = UserProfile(
                id=user.id,
                email=user.email,
                display_name=extract_display_name(user),
            )
            db.add(profile)
        else:
            if user.email is not None:
                profile.email = user.email

            display_name = extract_display_name(user)

            if display_name is not None:
                profile.display_name = display_name

        db.commit()
        db.refresh(profile)

        return profile

    except IntegrityError as exc:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="The authenticated user's profile conflicts with an existing profile.",
        ) from exc

    except SQLAlchemyError as exc:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Unable to synchronize the application user profile.",
        ) from exc
