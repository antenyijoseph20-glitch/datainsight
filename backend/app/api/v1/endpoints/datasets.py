from fastapi import (
    APIRouter,
    Depends,
    File,
    HTTPException,
    UploadFile,
    status,
)
from sqlalchemy.orm import Session
from supabase import Client

from backend.app.core.config import get_settings
from backend.app.core.security import (
    get_current_user,
    get_user_storage_client,
)
from backend.app.database.session import get_db
from backend.app.models import Dataset
from backend.app.schemas.auth import AuthenticatedUser
from backend.app.schemas.dataset import (
    DatasetListItem,
    DatasetInspectionResponse,
    DatasetUploadResponse,
)
from backend.app.services.dataset import inspect_dataset
from backend.app.services.dataset_upload import (
    upload_dataset as persist_dataset,
)


router = APIRouter(prefix="/datasets", tags=["Datasets"])


@router.get(
    "",
    response_model=list[DatasetListItem],
    status_code=status.HTTP_200_OK,
)
def list_datasets(
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[DatasetListItem]:
    """Return only datasets owned by the authenticated user."""

    datasets = (
        db.query(Dataset)
        .filter(Dataset.owner_id == current_user.id)
        .order_by(Dataset.created_at.desc())
        .all()
    )

    return [
        DatasetListItem(
            id=dataset.id,
            name=dataset.name,
            filename=dataset.original_filename,
            file_format=dataset.file_format,
            file_size_bytes=dataset.file_size_bytes,
            row_count=dataset.row_count,
            column_count=dataset.column_count,
            status=dataset.status,
            created_at=dataset.created_at,
        )
        for dataset in datasets
    ]


@router.post(
    "/inspect",
    response_model=DatasetInspectionResponse,
    status_code=status.HTTP_200_OK,
)
async def inspect_uploaded_dataset(
    file: UploadFile = File(...),
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> DatasetInspectionResponse:
    """Inspect an authenticated user's uploaded dataset without storing it."""

    settings = get_settings()
    max_size_bytes = settings.max_upload_size_mb * 1024 * 1024

    try:
        contents = await file.read(max_size_bytes + 1)

        result = inspect_dataset(
            filename=file.filename or "",
            contents=contents,
            max_size_bytes=max_size_bytes,
        )

        return DatasetInspectionResponse(**result)

    finally:
        await file.close()


@router.post(
    "/upload",
    response_model=DatasetUploadResponse,
    status_code=status.HTTP_201_CREATED,
)
def upload_dataset_endpoint(
    file: UploadFile = File(...),
    current_user: AuthenticatedUser = Depends(get_current_user),
    storage_client: Client = Depends(get_user_storage_client),
    db: Session = Depends(get_db),
) -> DatasetUploadResponse:
    """Store a validated dataset and register it for its authenticated owner."""

    settings = get_settings()
    max_size_bytes = settings.max_upload_size_mb * 1024 * 1024

    try:
        contents = file.file.read(max_size_bytes + 1)

        dataset = persist_dataset(
            db=db,
            user=current_user,
            storage_client=storage_client,
            bucket_name=settings.supabase_storage_bucket,
            filename=file.filename or "",
            contents=contents,
            max_size_bytes=max_size_bytes,
        )

        return DatasetUploadResponse(
            id=dataset.id,
            name=dataset.name,
            filename=dataset.original_filename,
            file_format=dataset.file_format,
            file_size_bytes=dataset.file_size_bytes,
            row_count=dataset.row_count,
            column_count=dataset.column_count,
            status=dataset.status,
            validation=dataset.dataset_metadata["validation"],
        )

    finally:
        file.file.close()