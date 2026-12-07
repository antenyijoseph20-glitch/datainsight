from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi import HTTPException
from sqlalchemy import create_engine, event, select
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from backend.app.models import Base, Dataset, UserProfile
from backend.app.schemas.auth import AuthenticatedUser
from backend.app.services.dataset_upload import upload_dataset


class FakeBucket:
    def __init__(self):
        self.uploaded = []
        self.removed = []
        self.upload_error = None
        self.remove_error = None

    def upload(self, path, contents, file_options=None):
        if self.upload_error:
            raise self.upload_error

        self.uploaded.append(
            {
                "path": path,
                "contents": contents,
                "file_options": file_options,
            }
        )

        return {"path": path}

    def remove(self, paths):
        if self.remove_error:
            raise self.remove_error

        self.removed.extend(paths)
        return [{"name": path} for path in paths]


class FakeStorage:
    def __init__(self):
        self.bucket = FakeBucket()

    def from_(self, bucket_name):
        assert bucket_name == "datainsight-datasets"
        return self.bucket


class FakeSupabaseClient:
    def __init__(self):
        self.storage = FakeStorage()


@pytest.fixture
def upload_context():
    engine = create_engine(
        "sqlite+pysqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    Base.metadata.create_all(engine)

    session_factory = sessionmaker(
        bind=engine,
        autoflush=False,
        expire_on_commit=False,
    )

    db = session_factory()

    user = AuthenticatedUser(
        id=uuid4(),
        email="upload-user@example.com",
        user_metadata={"display_name": "Upload User"},
    )

    storage = FakeSupabaseClient()

    try:
        yield db, user, storage
    finally:
        db.close()
        engine.dispose()


def perform_upload(db, user, storage, contents=None):
    return upload_dataset(
        db=db,
        user=user,
        storage_client=storage,
        bucket_name="datainsight-datasets",
        filename="sales.csv",
        contents=contents or b"product,quantity\nLaptop,2\nMouse,5\n",
        max_size_bytes=1024 * 1024,
    )


def test_upload_stores_file_and_creates_owned_dataset(upload_context):
    db, user, storage = upload_context

    dataset = perform_upload(db, user, storage)

    assert dataset.owner_id == user.id
    assert dataset.name == "sales"
    assert dataset.original_filename == "sales.csv"
    assert dataset.file_format == "csv"
    assert dataset.row_count == 2
    assert dataset.column_count == 2
    assert dataset.status == "uploaded"

    assert dataset.storage_path.startswith(
        f"{user.id}/{dataset.id}/"
    )

    assert len(storage.storage.bucket.uploaded) == 1

    uploaded = storage.storage.bucket.uploaded[0]

    assert uploaded["path"] == dataset.storage_path
    assert uploaded["file_options"]["content-type"] == "text/csv"
    assert uploaded["file_options"]["upsert"] == "false"

    profile = db.get(UserProfile, user.id)

    assert profile is not None
    assert profile.email == user.email

    persisted = db.get(Dataset, dataset.id)

    assert persisted is not None
    assert persisted.owner_id == user.id


def test_invalid_dataset_is_not_uploaded_or_persisted(upload_context):
    db, user, storage = upload_context

    with pytest.raises(HTTPException) as error:
        perform_upload(
            db,
            user,
            storage,
            contents=b"product,product\nLaptop,Mouse\n",
        )

    assert error.value.status_code == 422
    assert storage.storage.bucket.uploaded == []

    datasets = db.scalars(select(Dataset)).all()

    assert datasets == []


def test_storage_failure_does_not_create_dataset(upload_context):
    db, user, storage = upload_context

    storage.storage.bucket.upload_error = RuntimeError(
        "Storage unavailable"
    )

    with pytest.raises(HTTPException) as error:
        perform_upload(db, user, storage)

    assert error.value.status_code == 502

    datasets = db.scalars(select(Dataset)).all()

    assert datasets == []


def test_database_failure_triggers_storage_cleanup(upload_context):
    db, user, storage = upload_context

    def fail_dataset_commit(session):
        if any(isinstance(item, Dataset) for item in session.new):
            raise RuntimeError("Simulated database failure")

    event.listen(Session, "before_commit", fail_dataset_commit)

    try:
        with pytest.raises(HTTPException) as error:
            perform_upload(db, user, storage)

        assert error.value.status_code == 503

    finally:
        event.remove(Session, "before_commit", fail_dataset_commit)

    uploaded = storage.storage.bucket.uploaded

    assert len(uploaded) == 1

    uploaded_path = uploaded[0]["path"]

    assert storage.storage.bucket.removed == [uploaded_path]

    datasets = db.scalars(select(Dataset)).all()

    assert datasets == []


def test_storage_cleanup_failure_does_not_hide_database_failure(
    upload_context,
):
    db, user, storage = upload_context

    storage.storage.bucket.remove_error = RuntimeError(
        "Cleanup unavailable"
    )

    def fail_dataset_commit(session):
        if any(isinstance(item, Dataset) for item in session.new):
            raise RuntimeError("Simulated database failure")

    event.listen(Session, "before_commit", fail_dataset_commit)

    try:
        with pytest.raises(HTTPException) as error:
            perform_upload(db, user, storage)

        assert error.value.status_code == 503

    finally:
        event.remove(Session, "before_commit", fail_dataset_commit)