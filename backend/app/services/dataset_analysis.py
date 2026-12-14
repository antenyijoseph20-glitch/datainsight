import logging
import math

from fastapi import HTTPException, status

from datainsight.data.loader import load_dataset
from datainsight.data.profiler import profile_dataset
from datainsight.utils.exceptions import DataLoadError

from backend.app.services.dataset import NamedBytesIO


logger = logging.getLogger(__name__)


def _finite_or_none(value: float) -> float | None:
    return float(value) if math.isfinite(value) else None


def analyze_dataset(contents: bytes, filename: str) -> dict:
    """Build a JSON-safe, read-only analysis of a stored dataset."""

    try:
        dataframe = load_dataset(NamedBytesIO(contents, filename))
        profile = profile_dataset(dataframe)
    except DataLoadError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="The stored dataset could not be analyzed.",
        ) from exc
    except Exception as exc:
        logger.exception("Dataset analysis failed for %s", filename)
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="The stored dataset could not be analyzed.",
        ) from exc

    missing_values = sum(column.missing_count for column in profile.columns)
    insights = []

    if missing_values:
        insights.append({
            "title": "Missing values detected",
            "description": (
                f"The dataset contains {missing_values:,} missing values "
                "across its columns."
            ),
            "severity": "warning",
        })

    if profile.overview.duplicate_rows:
        insights.append({
            "title": "Duplicate rows detected",
            "description": (
                f"The dataset contains {profile.overview.duplicate_rows:,} "
                "duplicate rows."
            ),
            "severity": "warning",
        })

    empty_columns = [
        column.column_name
        for column in profile.columns
        if column.non_null_count == 0
    ]
    if empty_columns:
        insights.append({
            "title": "Empty columns detected",
            "description": (
                "These columns contain no values: "
                + ", ".join(empty_columns)
                + "."
            ),
            "severity": "warning",
        })

    if not insights:
        insights.append({
            "title": "No common data quality issues found",
            "description": (
                "No missing values, duplicate rows, or empty columns "
                "were found."
            ),
            "severity": "info",
        })

    return {
        "overview": {
            "total_rows": profile.overview.total_rows,
            "total_columns": profile.overview.total_columns,
            "duplicate_rows": profile.overview.duplicate_rows,
            "missing_values": missing_values,
            "memory_usage_bytes": profile.overview.memory_usage_bytes,
        },
        "columns": [
            {
                "column_name": column.column_name,
                "data_type": column.data_type,
                "non_null_count": column.non_null_count,
                "missing_count": column.missing_count,
                "missing_percentage": column.missing_percentage,
                "unique_values": column.unique_values,
            }
            for column in profile.columns
        ],
        "numerical_summaries": [
            {
                "column_name": summary.column_name,
                "count": summary.count,
                "mean": _finite_or_none(summary.mean),
                "median": _finite_or_none(summary.median),
                "standard_deviation": _finite_or_none(
                    summary.standard_deviation
                ),
                "minimum": _finite_or_none(summary.minimum),
                "maximum": _finite_or_none(summary.maximum),
                "first_quartile": _finite_or_none(
                    summary.first_quartile
                ),
                "third_quartile": _finite_or_none(
                    summary.third_quartile
                ),
            }
            for summary in profile.numerical_summaries
        ],
        "categorical_summaries": [
            {
                "column_name": summary.column_name,
                "unique_values": summary.unique_values,
                "most_frequent_value": summary.most_frequent_value,
                "most_frequent_count": summary.most_frequent_count,
            }
            for summary in profile.categorical_summaries
        ],
        "insights": insights,
    }
