from uuid import UUID
from datetime import datetime


from pydantic import BaseModel, Field


class DatasetValidationResult(BaseModel):
    is_valid: bool
    errors: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)


class DatasetInspectionResponse(BaseModel):
    filename: str
    file_format: str
    file_size_bytes: int
    row_count: int
    column_count: int
    validation: DatasetValidationResult


class DatasetUploadResponse(BaseModel):
    id: UUID
    name: str
    filename: str
    file_format: str
    file_size_bytes: int
    row_count: int
    column_count: int
    status: str
    validation: DatasetValidationResult

class DatasetListItem(BaseModel):
    id: UUID
    name: str
    filename: str
    file_format: str
    file_size_bytes: int
    row_count: int | None
    column_count: int | None
    status: str
    created_at: datetime
