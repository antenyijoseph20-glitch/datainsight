import uuid

import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.app.models import (
    AnalysisRun,
    Base,
    Dataset,
    UserProfile,
)


@pytest.fixture
def db_engine():
    engine = create_engine("sqlite+pysqlite:///:memory:")

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(connection, record):
        cursor = connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Base.metadata.create_all(engine)

    yield engine

    engine.dispose()


def create_user(session):
    user = UserProfile(
        id=uuid.uuid4(),
        email=f"{uuid.uuid4()}@example.com",
    )
    session.add(user)
    session.flush()
    return user


def create_dataset(session, owner):
    dataset = Dataset(
        id=uuid.uuid4(),
        owner_id=owner.id,
        name="Test dataset",
        original_filename="sales.csv",
        storage_path=f"{owner.id}/sales.csv",
        file_format="csv",
        file_size_bytes=1024,
    )
    session.add(dataset)
    session.flush()
    return dataset


def test_database_tables_and_relationships(db_engine):
    with Session(db_engine) as session:
        user = create_user(session)
        dataset = create_dataset(session, user)

        run = AnalysisRun(
            id=uuid.uuid4(),
            dataset_id=dataset.id,
            owner_id=user.id,
            analysis_type="statistical",
        )
        session.add(run)
        session.commit()

        assert dataset.owner.id == user.id
        assert run.dataset.id == dataset.id
        assert len(user.datasets) == 1


def test_analysis_run_cannot_use_another_users_dataset(db_engine):
    with Session(db_engine) as session:
        owner = create_user(session)
        another_user = create_user(session)
        dataset = create_dataset(session, owner)

        invalid_run = AnalysisRun(
            id=uuid.uuid4(),
            dataset_id=dataset.id,
            owner_id=another_user.id,
            analysis_type="statistical",
        )

        session.add(invalid_run)

        with pytest.raises(IntegrityError):
            session.commit()


def test_invalid_analysis_status_is_rejected(db_engine):
    with Session(db_engine) as session:
        user = create_user(session)
        dataset = create_dataset(session, user)

        invalid_run = AnalysisRun(
            id=uuid.uuid4(),
            dataset_id=dataset.id,
            owner_id=user.id,
            analysis_type="statistical",
            status="invalid",
        )

        session.add(invalid_run)

        with pytest.raises(IntegrityError):
            session.commit()
