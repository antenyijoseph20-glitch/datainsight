from uuid import uuid4

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from backend.app.models import Base, UserProfile
from backend.app.schemas.auth import AuthenticatedUser
from backend.app.services.user_profile import (
    extract_display_name,
    sync_user_profile,
)


def create_test_session():
    engine = create_engine("sqlite+pysqlite:///:memory:")

    Base.metadata.create_all(engine)

    session = Session(engine)

    return engine, session


def test_profile_is_created_for_authenticated_user():
    engine, db = create_test_session()
    user_id = uuid4()

    user = AuthenticatedUser(
        id=user_id,
        email="user@example.com",
        user_metadata={"display_name": "Test User"},
    )

    try:
        profile = sync_user_profile(db, user)

        assert profile.id == user_id
        assert profile.email == "user@example.com"
        assert profile.display_name == "Test User"

        stored_profile = db.get(UserProfile, user_id)
        assert stored_profile is not None

    finally:
        db.close()
        engine.dispose()


def test_existing_profile_is_updated():
    engine, db = create_test_session()
    user_id = uuid4()

    try:
        profile = UserProfile(
            id=user_id,
            email="old@example.com",
            display_name="Old Name",
        )

        db.add(profile)
        db.commit()

        user = AuthenticatedUser(
            id=user_id,
            email="new@example.com",
            user_metadata={"full_name": "New Name"},
        )

        updated_profile = sync_user_profile(db, user)

        assert updated_profile.email == "new@example.com"
        assert updated_profile.display_name == "New Name"

    finally:
        db.close()
        engine.dispose()


def test_missing_metadata_does_not_overwrite_existing_display_name():
    engine, db = create_test_session()
    user_id = uuid4()

    try:
        db.add(
            UserProfile(
                id=user_id,
                email="user@example.com",
                display_name="Existing Name",
            )
        )
        db.commit()

        user = AuthenticatedUser(
            id=user_id,
            email="user@example.com",
            user_metadata={},
        )

        profile = sync_user_profile(db, user)

        assert profile.display_name == "Existing Name"

    finally:
        db.close()
        engine.dispose()


def test_extract_display_name_supports_metadata_variants():
    user = AuthenticatedUser(
        id=uuid4(),
        user_metadata={"full_name": "  Example User  "},
    )

    assert extract_display_name(user) == "Example User"


def test_extract_display_name_returns_none_without_name():
    user = AuthenticatedUser(
        id=uuid4(),
        user_metadata={},
    )

    assert extract_display_name(user) is None
