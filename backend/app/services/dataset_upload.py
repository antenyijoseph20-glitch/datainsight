import logging
from pathlib import Path
from uuid import uuid4

from fastapi import HTTPException, status
from sqlalchemy.orm import Session
from supabase import Client

from backend.app.models import Dataset
from backend.app.schemas.auth import AuthenticatedUser
from backend.app.services.dataset import inspect_dataset
from backend.app.services.user_profile import sync_user_profile


logger = logging.getLogger(__name__)


CONTENT_TYPES = {
    "csv": "text/csv",
    "xlsx": (
        "application/vnd.openxmlformats-officedocument."
        "spreadsheetml.sheet"
    ),
}


def remove_stored_object(
    storage_client: Client,
    bucket_name: str,
    storage_path: str,
) -> None:
    """Attempt to remove an uploaded object after a failed DB operation."""

    try:
        storage_client.storage.from_(bucket_name).remove([storage_path])

    except Exception:
        logger.exception(
            "Failed to clean up Storage object after database failure: %s",
            storage_path,
        )


def upload_dataset(
    db: Session,
    user: AuthenticatedUser,
    storage_client: Client,
    bucket_name: str,
    filename: str,
    contents: bytes,
    max_size_bytes: int,
) -> Dataset:
    """Validate, store, and register a dataset owned by the authenticated user."""

    inspection = inspect_dataset(
        filename=filename,
        contents=contents,
        max_size_bytes=max_size_bytes,
    )

    validation = inspection["validation"]

    if not validation["is_valid"]:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail={
                "message": "The dataset contains validation errors.",
                "errors": validation["errors"],
                "warnings": validation["warnings"],
            },
        )

    if len(inspection["filename"]) > 255:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The filename exceeds the maximum allowed length.",
        )

    # Ensure the authenticated user exists in the application database.
    sync_user_profile(db, user)

    dataset_id = uuid4()
    safe_filename = inspection["filename"]

    # The first folder is the authenticated user's UUID.
    # The dataset UUID prevents collisions between uploads.
    storage_path = (
        f"{user.id}/{dataset_id}/{safe_filename}"
    )

    file_format = inspection["file_format"]
    content_type = CONTENT_TYPES[file_format]

    try:
        storage_client.storage.from_(bucket_name).upload(
            storage_path,
            contents,
            file_options={
                "content-type": content_type,
                "upsert": "false",
            },
        )

    except Exception as exc:
        logger.exception(
            "Dataset upload to Supabase Storage failed for user %s",
            user.id,
        )

        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Unable to store the uploaded dataset.",
        ) from exc

    dataset_name = Path(safe_filename).stem.strip()[:150] or "Dataset"

    dataset = Dataset(
        id=dataset_id,
        owner_id=user.id,
        name=dataset_name,
        original_filename=safe_filename,
        storage_path=storage_path,
        file_format=file_format,
        file_size_bytes=inspection["file_size_bytes"],
        row_count=inspection["row_count"],
        column_count=inspection["column_count"],
        status="uploaded",
        dataset_metadata={
            "validation": validation,
        },
    )

    try:
        db.add(dataset)
        db.commit()

    except Exception as exc:
        db.rollback()

        remove_stored_object(
            storage_client,
            bucket_name,
            storage_path,
        )

        logger.exception(
            "Dataset database persistence failed for user %s",
            user.id,
        )

        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Unable to register the uploaded dataset.",
        ) from exc

    return dataset