from types import SimpleNamespace
from datetime import datetime, timedelta, timezone
from uuid import uuid4
from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.app.api.v1.endpoints import datasets
from backend.app.core.security import (
    get_current_user,
    get_user_storage_client,
)
from backend.app.database.session import get_db
from backend.app.main import app
from backend.app.models import Base, Dataset, UserProfile
from backend.app.schemas.auth import AuthenticatedUser


class FakeBucket:
    def __init__(self):
        self.uploaded = []
        self.removed = []
        self.upload_error = None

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
def authenticated_client():
    user = AuthenticatedUser(
        id=uuid4(),
        email="dataset-user@example.com",
        user_metadata={},
    )

    app.dependency_overrides[get_current_user] = lambda: user

    try:
        with TestClient(app) as client:
            yield client
    finally:
        app.dependency_overrides.pop(get_current_user, None)


@pytest.fixture
def upload_client():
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

    user = AuthenticatedUser(
        id=uuid4(),
        email="upload-user@example.com",
        user_metadata={},
    )

    storage = FakeSupabaseClient()

    def override_get_db():
        with test_session_factory() as db:
            yield db

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_current_user] = lambda: user
    app.dependency_overrides[get_user_storage_client] = lambda: storage

    try:
        with TestClient(app) as client:
            yield client, test_session_factory, user, storage
    finally:
        app.dependency_overrides.pop(get_db, None)
        app.dependency_overrides.pop(get_current_user, None)
        app.dependency_overrides.pop(get_user_storage_client, None)
        engine.dispose()


@pytest.fixture
def small_upload_limit(monkeypatch):
    monkeypatch.setattr(
        datasets,
        "get_settings",
        lambda: SimpleNamespace(
            max_upload_size_mb=1,
            supabase_storage_bucket="datainsight-datasets",
        ),
    )


def test_inspect_endpoint_requires_authentication():
    with TestClient(app) as client:
        response = client.post(
            "/api/v1/datasets/inspect",
            files={
                "file": (
                    "sales.csv",
                    b"product,quantity\nLaptop,2\n",
                    "text/csv",
                )
            },
        )

    assert response.status_code == 401


def test_inspect_endpoint_accepts_valid_csv(
    authenticated_client,
    small_upload_limit,
):
    response = authenticated_client.post(
        "/api/v1/datasets/inspect",
        files={
            "file": (
                "sales.csv",
                b"product,quantity\nLaptop,2\nMouse,5\n",
                "text/csv",
            )
        },
    )

    assert response.status_code == 200, response.text

    result = response.json()

    assert result["filename"] == "sales.csv"
    assert result["file_format"] == "csv"
    assert result["row_count"] == 2
    assert result["column_count"] == 2
    assert result["validation"]["is_valid"] is True


def test_inspect_endpoint_rejects_unsupported_format(
    authenticated_client,
    small_upload_limit,
):
    response = authenticated_client.post(
        "/api/v1/datasets/inspect",
        files={
            "file": (
                "sales.txt",
                b"some data",
                "text/plain",
            )
        },
    )

    assert response.status_code == 415


def test_inspect_endpoint_rejects_oversized_upload(
    authenticated_client,
    small_upload_limit,
):
    response = authenticated_client.post(
        "/api/v1/datasets/inspect",
        files={
            "file": (
                "large.csv",
                b"a" * (1024 * 1024 + 1),
                "text/csv",
            )
        },
    )

    assert response.status_code == 413


def test_inspect_endpoint_returns_validation_errors(
    authenticated_client,
    small_upload_limit,
):
    response = authenticated_client.post(
        "/api/v1/datasets/inspect",
        files={
            "file": (
                "duplicate.csv",
                b"product,product\nLaptop,Mouse\n",
                "text/csv",
            )
        },
    )

    assert response.status_code == 200, response.text

    validation = response.json()["validation"]

    assert validation["is_valid"] is False
    assert any(
        "Duplicate column names" in error
        for error in validation["errors"]
    )


def test_upload_endpoint_requires_authentication():
    with TestClient(app) as client:
        response = client.post(
            "/api/v1/datasets/upload",
            files={
                "file": (
                    "sales.csv",
                    b"product,quantity\nLaptop,2\n",
                    "text/csv",
                )
            },
        )

    assert response.status_code == 401


def test_upload_endpoint_stores_dataset_and_returns_metadata(
    upload_client,
    small_upload_limit,
):
    client, session_factory, user, storage = upload_client

    response = client.post(
        "/api/v1/datasets/upload",
        files={
            "file": (
                "sales.csv",
                b"product,quantity\nLaptop,2\nMouse,5\n",
                "text/csv",
            )
        },
    )

    assert response.status_code == 201, response.text

    result = response.json()

    assert result["name"] == "sales"
    assert result["filename"] == "sales.csv"
    assert result["file_format"] == "csv"
    assert result["row_count"] == 2
    assert result["column_count"] == 2
    assert result["status"] == "uploaded"
    assert result["validation"]["is_valid"] is True

    assert len(storage.storage.bucket.uploaded) == 1

    with session_factory() as db:
        dataset = db.get(Dataset, UUID(result["id"]))

        assert dataset is not None
        assert dataset.owner_id == user.id
        assert dataset.storage_path.startswith(
            f"{user.id}/{dataset.id}/"
        )


def test_upload_endpoint_rejects_invalid_dataset(
    upload_client,
    small_upload_limit,
):
    client, session_factory, _, storage = upload_client

    response = client.post(
        "/api/v1/datasets/upload",
        files={
            "file": (
                "duplicate.csv",
                b"product,product\nLaptop,Mouse\n",
                "text/csv",
            )
        },
    )

    assert response.status_code == 422
    assert len(storage.storage.bucket.uploaded) == 0

    with session_factory() as db:
        assert db.query(Dataset).count() == 0


def test_upload_endpoint_handles_storage_failure(
    upload_client,
    small_upload_limit,
):
    client, session_factory, _, storage = upload_client

    storage.storage.bucket.upload_error = RuntimeError(
        "Storage unavailable"
    )

    response = client.post(
        "/api/v1/datasets/upload",
        files={
            "file": (
                "sales.csv",
                b"product,quantity\nLaptop,2\n",
                "text/csv",
            )
        },
    )

    assert response.status_code == 502

    with session_factory() as db:
        assert db.query(Dataset).count() == 0


def test_upload_endpoint_rejects_oversized_file(
    upload_client,
    small_upload_limit,
):
    client, _, _, storage = upload_client

    response = client.post(
        "/api/v1/datasets/upload",
        files={
            "file": (
                "large.csv",
                b"a" * (1024 * 1024 + 1),
                "text/csv",
            )
        },
    )

    assert response.status_code == 413
    assert storage.storage.bucket.uploaded == []


def test_list_datasets_requires_authentication():
    with TestClient(app) as client:
        response = client.get("/api/v1/datasets")

    assert response.status_code == 401


def test_list_datasets_returns_only_owner_records_newest_first(
    upload_client,
):
    client, session_factory, user, _ = upload_client

    other_user_id = uuid4()
    now = datetime.now(timezone.utc)

    with session_factory() as db:
        db.add_all([
            UserProfile(id=user.id, email=user.email),
            UserProfile(
                id=other_user_id,
                email="another-user@example.com",
            ),
        ])
        db.flush()

        older_id = uuid4()
        newer_id = uuid4()
        foreign_id = uuid4()

        db.add_all([
            Dataset(
                id=older_id,
                owner_id=user.id,
                name="Older dataset",
                original_filename="older.csv",
                storage_path=f"{user.id}/{older_id}/older.csv",
                file_format="csv",
                file_size_bytes=100,
                row_count=5,
                column_count=2,
                status="uploaded",
                created_at=now - timedelta(days=2),
            ),
            Dataset(
                id=newer_id,
                owner_id=user.id,
                name="Newer dataset",
                original_filename="newer.csv",
                storage_path=f"{user.id}/{newer_id}/newer.csv",
                file_format="csv",
                file_size_bytes=200,
                row_count=10,
                column_count=3,
                status="uploaded",
                created_at=now,
            ),
            Dataset(
                id=foreign_id,
                owner_id=other_user_id,
                name="Private foreign dataset",
                original_filename="private.csv",
                storage_path=f"{other_user_id}/{foreign_id}/private.csv",
                file_format="csv",
                file_size_bytes=300,
                row_count=15,
                column_count=4,
                status="uploaded",
                created_at=now + timedelta(days=1),
            ),
        ])
        db.commit()

    response = client.get("/api/v1/datasets")

    assert response.status_code == 200, response.text

    results = response.json()

    assert len(results) == 2
    assert [item["id"] for item in results] == [
        str(newer_id),
        str(older_id),
    ]
    assert all(
        item["name"] != "Private foreign dataset"
        for item in results
    )

    assert results[0]["filename"] == "newer.csv"
    assert results[0]["file_format"] == "csv"
    assert results[0]["row_count"] == 10
    assert results[0]["column_count"] == 3
    assert results[0]["status"] == "uploaded"
    assert "created_at" in results[0]
    assert "storage_path" not in results[0]
    assert "dataset_metadata" not in results[0]


def test_list_datasets_returns_empty_list_for_new_user(upload_client):
    client, session_factory, user, _ = upload_client

    with session_factory() as db:
        db.add(UserProfile(id=user.id, email=user.email))
        db.commit()

    response = client.get("/api/v1/datasets")

    assert response.status_code == 200
    assert response.json() == []
