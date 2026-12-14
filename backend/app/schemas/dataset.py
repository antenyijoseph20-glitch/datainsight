from uuid import UUID
from datetime import datetime
from typing import Any, Literal


from pydantic import BaseModel, ConfigDict, Field, FiniteFloat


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


class DatasetAnalysisOverview(BaseModel):
    total_rows: int
    total_columns: int
    duplicate_rows: int
    missing_values: int
    memory_usage_bytes: int


class DatasetColumnProfile(BaseModel):
    column_name: str
    data_type: str
    non_null_count: int
    missing_count: int
    missing_percentage: float
    unique_values: int


class DatasetNumericalSummary(BaseModel):
    column_name: str
    count: int
    mean: float | None
    median: float | None
    standard_deviation: float | None
    minimum: float | None
    maximum: float | None
    first_quartile: float | None
    third_quartile: float | None


class DatasetCategoricalSummary(BaseModel):
    column_name: str
    unique_values: int
    most_frequent_value: str | None
    most_frequent_count: int


class DatasetAnalysisInsight(BaseModel):
    title: str
    description: str
    severity: Literal["info", "warning"]


class DatasetAnalysisResponse(BaseModel):
    dataset_id: UUID
    filename: str
    overview: DatasetAnalysisOverview
    columns: list[DatasetColumnProfile]
    numerical_summaries: list[DatasetNumericalSummary]
    categorical_summaries: list[DatasetCategoricalSummary]
    insights: list[DatasetAnalysisInsight]


class DatasetCleaningRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    trim_whitespace: bool = False
    normalize_column_names: bool = False
    drop_duplicates: bool = False
    fill_missing_values: dict[str, str | int | FiniteFloat | bool] = Field(
        default_factory=dict
    )
    drop_missing_rows: list[str] = Field(default_factory=list)
    type_conversions: dict[
        str,
        Literal[
            "numeric",
            "datetime",
            "string",
            "float64",
            "int64",
            "category",
        ],
    ] = Field(default_factory=dict)
    outlier_columns: list[str] = Field(default_factory=list)


class DatasetCleaningAction(BaseModel):
    action: str
    column_name: str | None
    rows_affected: int
    details: str


class DatasetCleaningResponse(BaseModel):
    dataset_id: UUID
    filename: str
    original_rows: int
    cleaned_rows: int
    actions: list[DatasetCleaningAction]
    outlier_flags: dict[str, list[int]]
    preview: list[dict[str, Any]]
