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
from backend.app.models import AnalysisRun, Base, Dataset, UserProfile
from backend.app.schemas.auth import AuthenticatedUser


class FakeBucket:
    def __init__(self):
        self.uploaded = []
        self.removed = []
        self.upload_error = None
        self.download_error = None
        self.downloaded = []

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

    def download(self, path):
        if self.download_error:
            raise self.download_error

        self.downloaded.append(path)
        for upload in self.uploaded:
            if upload["path"] == path:
                return upload["contents"]

        raise FileNotFoundError(path)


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


def test_analysis_endpoint_returns_profile_and_handles_non_finite_stats(
    upload_client,
    small_upload_limit,
):
    client, _, _, storage = upload_client
    upload = client.post(
        "/api/v1/datasets/upload",
        files={
            "file": (
                "scores.csv",
                b"score,team,empty\n1,red,\n",
                "text/csv",
            )
        },
    )
    assert upload.status_code == 201, upload.text

    response = client.get(
        f"/api/v1/datasets/{upload.json()['id']}/analysis"
    )

    assert response.status_code == 200, response.text
    analysis = response.json()
    assert analysis["filename"] == "scores.csv"
    assert analysis["overview"]["total_rows"] == 1
    assert analysis["overview"]["total_columns"] == 3
    assert analysis["overview"]["missing_values"] == 1
    assert analysis["columns"][0]["column_name"] == "score"
    assert analysis["numerical_summaries"][0]["standard_deviation"] is None
    assert any(
        insight["title"] == "Missing values detected"
        for insight in analysis["insights"]
    )
    assert len(storage.storage.bucket.downloaded) == 1


def test_analysis_endpoint_does_not_expose_another_users_dataset(
    upload_client,
):
    client, session_factory, _, storage = upload_client
    other_user_id = uuid4()
    dataset_id = uuid4()

    with session_factory() as db:
        db.add(UserProfile(id=other_user_id, email="other@example.com"))
        db.flush()
        db.add(
            Dataset(
                id=dataset_id,
                owner_id=other_user_id,
                name="Private dataset",
                original_filename="private.csv",
                storage_path=f"{other_user_id}/{dataset_id}/private.csv",
                file_format="csv",
                file_size_bytes=10,
                row_count=1,
                column_count=1,
                status="uploaded",
            )
        )
        db.commit()

    response = client.get(f"/api/v1/datasets/{dataset_id}/analysis")

    assert response.status_code == 404
    assert storage.storage.bucket.downloaded == []


def test_cleaning_and_reports_do_not_expose_another_users_dataset(
    upload_client,
):
    client, session_factory, _, storage = upload_client
    other_user_id = uuid4()
    dataset_id = uuid4()

    with session_factory() as db:
        db.add(UserProfile(id=other_user_id, email="other@example.com"))
        db.flush()
        db.add(
            Dataset(
                id=dataset_id,
                owner_id=other_user_id,
                name="Private dataset",
                original_filename="private.csv",
                storage_path=f"{other_user_id}/{dataset_id}/private.csv",
                file_format="csv",
                file_size_bytes=10,
                row_count=1,
                column_count=1,
                status="uploaded",
            )
        )
        db.commit()

    clean_response = client.post(
        f"/api/v1/datasets/{dataset_id}/clean",
        json={"drop_duplicates": True},
    )
    report_response = client.get(
        f"/api/v1/datasets/{dataset_id}/report"
    )

    assert clean_response.status_code == 404
    assert report_response.status_code == 404
    assert storage.storage.bucket.downloaded == []


def test_analysis_endpoint_reports_storage_failures(
    upload_client,
    small_upload_limit,
):
    client, _, _, storage = upload_client
    upload = client.post(
        "/api/v1/datasets/upload",
        files={
            "file": (
                "scores.csv",
                b"score\n1\n",
                "text/csv",
            )
        },
    )
    assert upload.status_code == 201, upload.text
    storage.storage.bucket.download_error = RuntimeError("Storage unavailable")

    response = client.get(
        f"/api/v1/datasets/{upload.json()['id']}/analysis"
    )

    assert response.status_code == 502
    assert response.json()["detail"] == (
        "Unable to retrieve the dataset."
    )


def test_clean_endpoint_previews_changes_without_modifying_source(
    upload_client,
    small_upload_limit,
):
    client, _, _, _ = upload_client
    upload = client.post(
        "/api/v1/datasets/upload",
        files={
            "file": (
                "customers.csv",
                b"Name,score\n Alpha ,2\nAlpha,2\nBeta,4\n",
                "text/csv",
            )
        },
    )
    assert upload.status_code == 201, upload.text
    dataset_id = upload.json()["id"]

    response = client.post(
        f"/api/v1/datasets/{dataset_id}/clean",
        json={
            "trim_whitespace": True,
            "drop_duplicates": True,
        },
    )

    assert response.status_code == 200, response.text
    result = response.json()
    assert result["original_rows"] == 3
    assert result["cleaned_rows"] == 2
    assert [row["Name"] for row in result["preview"]] == ["Alpha", "Beta"]
    assert {action["action"] for action in result["actions"]} == {
        "trim_whitespace",
        "drop_duplicates",
    }

    analysis = client.get(
        f"/api/v1/datasets/{dataset_id}/analysis"
    )
    assert analysis.json()["overview"]["total_rows"] == 3


def test_clean_endpoint_rejects_unknown_columns(upload_client):
    client, _, _, _ = upload_client
    upload = client.post(
        "/api/v1/datasets/upload",
        files={
            "file": (
                "customers.csv",
                b"Name,score\nAlpha,2\n",
                "text/csv",
            )
        },
    )
    assert upload.status_code == 201, upload.text

    response = client.post(
        f"/api/v1/datasets/{upload.json()['id']}/clean",
        json={"drop_missing_rows": ["missing_column"]},
    )

    assert response.status_code == 422
    assert "missing_column" in response.json()["detail"]


def test_clean_endpoint_maps_column_options_when_normalizing_names(
    upload_client,
):
    client, _, _, _ = upload_client
    upload = client.post(
        "/api/v1/datasets/upload",
        files={
            "file": (
                "customers.csv",
                b"Product Name,Region\n Alpha ,North\n,South\n",
                "text/csv",
            )
        },
    )
    assert upload.status_code == 201, upload.text

    response = client.post(
        f"/api/v1/datasets/{upload.json()['id']}/clean",
        json={
            "normalize_column_names": True,
            "trim_whitespace": True,
            "drop_missing_rows": ["Product Name"],
        },
    )

    assert response.status_code == 200, response.text
    result = response.json()
    assert result["cleaned_rows"] == 1
    assert result["preview"] == [
        {"product_name": "Alpha", "region": "North"}
    ]


def test_clean_endpoint_fills_converts_and_flags_outliers(upload_client):
    client, _, _, _ = upload_client
    upload = client.post(
        "/api/v1/datasets/upload",
        files={
            "file": (
                "scores.csv",
                b"score,group\n1,2\n,3\n3,4\n100,5\n",
                "text/csv",
            )
        },
    )
    assert upload.status_code == 201, upload.text

    response = client.post(
        f"/api/v1/datasets/{upload.json()['id']}/clean",
        json={
            "fill_missing_values": {"score": 2},
            "type_conversions": {"group": "string"},
            "outlier_columns": ["score"],
        },
    )

    assert response.status_code == 200, response.text
    result = response.json()
    assert result["preview"][1]["score"] == 2
    assert result["outlier_flags"]["score"] == [3]
    assert any(
        action["action"] == "convert_data_type"
        for action in result["actions"]
    )


def test_clean_export_downloads_transformed_csv(upload_client, small_upload_limit):
    client, _, _, _ = upload_client
    upload = client.post(
        "/api/v1/datasets/upload",
        files={
            "file": (
                "customers.csv",
                b"Name,score\n Alpha ,2\nAlpha,2\nBeta,4\n",
                "text/csv",
            )
        },
    )
    assert upload.status_code == 201, upload.text

    response = client.post(
        f"/api/v1/datasets/{upload.json()['id']}/clean/export",
        json={
            "trim_whitespace": True,
            "drop_duplicates": True,
        },
    )

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/csv")
    assert "customers-cleaned.csv" in response.headers["content-disposition"]
    assert response.content.decode("utf-8-sig") == "Name,score\nAlpha,2\nBeta,4\n"


@pytest.mark.parametrize(
    ("report_format", "content_type", "expected"),
    [
        ("markdown", "text/markdown", "# Data Quality Report"),
        ("html", "text/html", "<!DOCTYPE html>"),
    ],
)
def test_report_endpoint_downloads_requested_format(
    upload_client,
    small_upload_limit,
    report_format,
    content_type,
    expected,
):
    client, _, _, _ = upload_client
    upload = client.post(
        "/api/v1/datasets/upload",
        files={
            "file": (
                "customers.csv",
                b"name,score\nAlpha,2\nBeta,4\n",
                "text/csv",
            )
        },
    )
    assert upload.status_code == 201, upload.text

    response = client.get(
        f"/api/v1/datasets/{upload.json()['id']}/report",
        params={"format": report_format},
    )

    assert response.status_code == 200, response.text
    assert response.headers["content-type"].startswith(content_type)
    assert expected in response.text
    assert f"customers-report.{ 'md' if report_format == 'markdown' else 'html' }" in (
        response.headers["content-disposition"]
    )


def test_activity_endpoint_tracks_analysis_cleaning_and_reports(
    upload_client,
    small_upload_limit,
):
    client, session_factory, _, _ = upload_client
    upload = client.post(
        "/api/v1/datasets/upload",
        files={
            "file": (
                "customers.csv",
                b"name,score\nAlpha,2\nBeta,4\n",
                "text/csv",
            )
        },
    )
    assert upload.status_code == 201, upload.text
    dataset_id = upload.json()["id"]

    analysis = client.get(f"/api/v1/datasets/{dataset_id}/analysis")
    cleaning = client.post(
        f"/api/v1/datasets/{dataset_id}/clean",
        json={"drop_duplicates": True},
    )
    report = client.get(f"/api/v1/datasets/{dataset_id}/report")

    assert analysis.status_code == 200, analysis.text
    assert cleaning.status_code == 200, cleaning.text
    assert report.status_code == 200, report.text

    other_user_id = uuid4()
    other_dataset_id = uuid4()
    with session_factory() as db:
        db.add(
            UserProfile(
                id=other_user_id,
                email="another-user@example.com",
            )
        )
        db.flush()
        db.add(
            Dataset(
                id=other_dataset_id,
                owner_id=other_user_id,
                name="Other user's data",
                original_filename="other.csv",
                storage_path=f"{other_user_id}/{other_dataset_id}/other.csv",
                file_format="csv",
                file_size_bytes=10,
                row_count=1,
                column_count=1,
                status="uploaded",
            )
        )
        db.flush()
        db.add(
            AnalysisRun(
                dataset_id=other_dataset_id,
                owner_id=other_user_id,
                analysis_type="profile",
                status="completed",
                parameters={},
                result_summary={},
            )
        )
        db.commit()

    response = client.get("/api/v1/activity")

    assert response.status_code == 200, response.text
    result = response.json()
    assert result["analyses_completed"] == 1
    assert result["cleaning_operations"] == 1
    assert result["reports_generated"] == 1
    assert {item["activity_type"] for item in result["recent_activity"]} == {
        "analysis",
        "cleaning",
        "report",
    }
    assert all(
        item["dataset_name"] == "customers"
        for item in result["recent_activity"]
    )


def test_activity_endpoint_requires_authentication():
    with TestClient(app) as client:
        response = client.get("/api/v1/activity")

    assert response.status_code == 401
