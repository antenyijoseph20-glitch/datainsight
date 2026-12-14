import logging
import re
from pathlib import Path
from typing import Literal
from uuid import UUID

from fastapi import (
    APIRouter,
    Depends,
    File,
    HTTPException,
    Query,
    Response,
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
    DatasetAnalysisResponse,
    DatasetCleaningRequest,
    DatasetCleaningResponse,
    DatasetListItem,
    DatasetInspectionResponse,
    DatasetUploadResponse,
)
from backend.app.services.dataset import inspect_dataset
from backend.app.services.dataset_analysis import analyze_dataset
from backend.app.services.dataset_workflows import (
    clean_stored_dataset,
    generate_stored_dataset_report,
)
from backend.app.services.activity import (
    record_analysis,
    record_cleaning,
    record_report,
)
from backend.app.services.dataset_upload import (
    upload_dataset as persist_dataset,
)
from datainsight.data.cleaner import CleaningConfig
from datainsight.reporting.exporter import normalize_json_values
from datainsight.reporting.report_generator import generate_html_report


router = APIRouter(prefix="/datasets", tags=["Datasets"])
logger = logging.getLogger(__name__)


def _get_owned_dataset(
    dataset_id: UUID,
    current_user: AuthenticatedUser,
    db: Session,
) -> Dataset:
    dataset = (
        db.query(Dataset)
        .filter(
            Dataset.id == dataset_id,
            Dataset.owner_id == current_user.id,
        )
        .first()
    )

    if dataset is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Dataset not found.",
        )

    return dataset


def _download_dataset_contents(
    dataset: Dataset,
    current_user: AuthenticatedUser,
    storage_client: Client,
) -> bytes:
    try:
        contents = (
            storage_client.storage
            .from_(get_settings().supabase_storage_bucket)
            .download(dataset.storage_path)
        )
    except Exception as exc:
        logger.exception(
            "Dataset download failed during processing for user %s",
            current_user.id,
        )
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Unable to retrieve the dataset.",
        ) from exc

    if not isinstance(contents, bytes):
        logger.error(
            "Storage returned invalid dataset contents for dataset %s",
            dataset.id,
        )
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Unable to retrieve the dataset.",
        )

    return contents


def _download_filename(dataset: Dataset, suffix: str) -> str:
    stem = Path(dataset.original_filename).stem
    safe_stem = re.sub(r"[^A-Za-z0-9._-]+", "_", stem).strip("._")
    return f"{safe_stem or 'dataset'}-{suffix}"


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


@router.get(
    "/{dataset_id}/analysis",
    response_model=DatasetAnalysisResponse,
    status_code=status.HTTP_200_OK,
)
def get_dataset_analysis(
    dataset_id: UUID,
    current_user: AuthenticatedUser = Depends(get_current_user),
    storage_client: Client = Depends(get_user_storage_client),
    db: Session = Depends(get_db),
) -> DatasetAnalysisResponse:
    """Analyze a dataset belonging to the authenticated user."""

    dataset = _get_owned_dataset(
        dataset_id,
        current_user,
        db,
    )
    contents = _download_dataset_contents(
        dataset,
        current_user,
        storage_client,
    )

    analysis = analyze_dataset(contents, dataset.original_filename)
    response = DatasetAnalysisResponse(
        dataset_id=dataset.id,
        filename=dataset.original_filename,
        **analysis,
    )
    record_analysis(db, dataset, current_user, analysis)
    return response


@router.post(
    "/{dataset_id}/clean",
    response_model=DatasetCleaningResponse,
    status_code=status.HTTP_200_OK,
)
def clean_dataset_endpoint(
    dataset_id: UUID,
    cleaning_request: DatasetCleaningRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
    storage_client: Client = Depends(get_user_storage_client),
    db: Session = Depends(get_db),
) -> DatasetCleaningResponse:
    """Preview explicit cleaning operations without modifying the source."""

    dataset = _get_owned_dataset(dataset_id, current_user, db)
    contents = _download_dataset_contents(
        dataset,
        current_user,
        storage_client,
    )
    cleaning_config = CleaningConfig(**cleaning_request.model_dump())
    original_rows, result = clean_stored_dataset(
        contents,
        dataset.original_filename,
        cleaning_config,
    )
    actions = [
        {
            "action": action.action,
            "column_name": action.column_name,
            "rows_affected": action.rows_affected,
            "details": action.details,
        }
        for action in result.actions
    ]
    response = DatasetCleaningResponse(
        dataset_id=dataset.id,
        filename=dataset.original_filename,
        original_rows=original_rows,
        cleaned_rows=len(result.dataframe),
        actions=actions,
        outlier_flags=result.outlier_flags,
        preview=normalize_json_values(
            result.dataframe.head(10).to_dict(orient="records")
        ),
    )
    record_cleaning(
        db,
        dataset,
        current_user,
        cleaning_request.model_dump(mode="json"),
        original_rows,
        len(result.dataframe),
        actions,
    )
    return response


@router.post(
    "/{dataset_id}/clean/export",
    response_class=Response,
    status_code=status.HTTP_200_OK,
)
def export_cleaned_dataset(
    dataset_id: UUID,
    cleaning_request: DatasetCleaningRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
    storage_client: Client = Depends(get_user_storage_client),
    db: Session = Depends(get_db),
) -> Response:
    """Download a cleaned CSV while leaving the stored source untouched."""

    dataset = _get_owned_dataset(dataset_id, current_user, db)
    contents = _download_dataset_contents(
        dataset,
        current_user,
        storage_client,
    )
    cleaning_config = CleaningConfig(**cleaning_request.model_dump())
    _, result = clean_stored_dataset(
        contents,
        dataset.original_filename,
        cleaning_config,
    )

    return Response(
        content=result.dataframe.to_csv(index=False).encode("utf-8-sig"),
        media_type="text/csv",
        headers={
            "Content-Disposition": (
                "attachment; filename="
                f'"{_download_filename(dataset, "cleaned.csv")}"'
            )
        },
    )


@router.get(
    "/{dataset_id}/report",
    response_class=Response,
    status_code=status.HTTP_200_OK,
)
def download_dataset_report(
    dataset_id: UUID,
    report_format: Literal["markdown", "html"] = Query(
        default="html",
        alias="format",
    ),
    current_user: AuthenticatedUser = Depends(get_current_user),
    storage_client: Client = Depends(get_user_storage_client),
    db: Session = Depends(get_db),
) -> Response:
    """Download a Markdown or HTML data-quality report."""

    dataset = _get_owned_dataset(dataset_id, current_user, db)
    contents = _download_dataset_contents(
        dataset,
        current_user,
        storage_client,
    )
    markdown_content = generate_stored_dataset_report(
        contents,
        dataset.original_filename,
    )
    if report_format == "html":
        content = generate_html_report(
            markdown_content,
            title=f"Data Quality Report - {dataset.name}",
        )
        extension = "html"
        media_type = "text/html"
    else:
        content = markdown_content
        extension = "md"
        media_type = "text/markdown"

    record_report(db, dataset, current_user, report_format)

    return Response(
        content=content.encode("utf-8"),
        media_type=media_type,
        headers={
            "Content-Disposition": (
                "attachment; filename="
                f'"{_download_filename(dataset, f"report.{extension}")}"'
            )
        },
    )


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