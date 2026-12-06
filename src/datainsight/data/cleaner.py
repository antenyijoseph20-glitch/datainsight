
from dataclasses import dataclass, field
import re
from typing import Any

import pandas as pd


@dataclass
class CleaningConfig:
    """User-configurable dataset cleaning options."""

    trim_whitespace: bool = False
    normalize_column_names: bool = False
    drop_duplicates: bool = False
    fill_missing_values: dict[str, Any] = field(default_factory=dict)
    drop_missing_rows: list[str] = field(default_factory=list)
    type_conversions: dict[str, str] = field(default_factory=dict)
    outlier_columns: list[str] = field(default_factory=list)


@dataclass
class CleaningAction:
    """Record of an operation performed during cleaning."""

    action: str
    column_name: str | None
    rows_affected: int
    details: str


@dataclass
class CleaningResult:
    """Complete result returned by the cleaning process."""

    dataframe: pd.DataFrame
    actions: list[CleaningAction]
    outlier_flags: dict[str, list[int]]


def _normalize_column_name(column_name: str) -> str:
    """Convert a column name into a consistent snake_case format."""

    normalized = str(column_name).strip().lower()
    normalized = re.sub(r"[^a-z0-9]+", "_", normalized)
    return normalized.strip("_")


def _validate_columns(
    dataframe: pd.DataFrame,
    columns: list[str],
) -> None:
    """Ensure all requested columns exist."""

    missing_columns = [
        column for column in columns
        if column not in dataframe.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Columns not found in dataset: {missing_columns}"
        )


def _detect_outliers(series: pd.Series) -> tuple[list[int], float, float]:
    """Detect outliers using the interquartile range method."""

    numeric_series = pd.to_numeric(series, errors="raise")

    if numeric_series.dropna().empty:
        return [], float("nan"), float("nan")

    first_quartile = numeric_series.quantile(0.25)
    third_quartile = numeric_series.quantile(0.75)
    interquartile_range = third_quartile - first_quartile

    lower_bound = first_quartile - (1.5 * interquartile_range)
    upper_bound = third_quartile + (1.5 * interquartile_range)

    outlier_mask = (
        (numeric_series < lower_bound)
        | (numeric_series > upper_bound)
    ).fillna(False)

    # Return row positions rather than index labels.
    outlier_positions = [
        position
        for position, is_outlier in enumerate(outlier_mask)
        if is_outlier
    ]

    return (
        outlier_positions,
        float(lower_bound),
        float(upper_bound),
    )


def clean_dataset(
    dataframe: pd.DataFrame,
    config: CleaningConfig | None = None,
) -> CleaningResult:
    """
    Clean a copy of a DataFrame using explicitly configured operations.

    The original DataFrame is never modified.
    """

    if not isinstance(dataframe, pd.DataFrame):
        raise TypeError("Expected a pandas DataFrame.")

    if not dataframe.columns.is_unique:
        raise ValueError(
            "Dataset contains duplicate column names. "
            "Validate the dataset before cleaning."
        )

    config = config or CleaningConfig()

    cleaned = dataframe.copy(deep=True)
    actions: list[CleaningAction] = []
    outlier_flags: dict[str, list[int]] = {}

    # 1. Normalize column names when requested.
    if config.normalize_column_names:
        original_names = list(cleaned.columns)
        normalized_names = [
            _normalize_column_name(str(column))
            for column in original_names
        ]

        if len(set(normalized_names)) != len(normalized_names):
            raise ValueError(
                "Column name normalization would create duplicate names."
            )

        cleaned.columns = normalized_names

        for old_name, new_name in zip(
            original_names, normalized_names
        ):
            if old_name != new_name:
                actions.append(
                    CleaningAction(
                        action="normalize_column_name",
                        column_name=new_name,
                        rows_affected=0,
                        details=f"Renamed '{old_name}' to '{new_name}'.",
                    )
                )

    # 2. Trim whitespace from text columns.
    if config.trim_whitespace:
        for column in cleaned.columns:
            series = cleaned[column]

            if (
                pd.api.types.is_object_dtype(series.dtype)
                or pd.api.types.is_string_dtype(series.dtype)
            ):
                trimmed = series.map(
                    lambda value: (
                        value.strip()
                        if isinstance(value, str)
                        else value
                    )
                )

                changed_count = sum(
                    isinstance(original, str) and original != cleaned_value
                    for original, cleaned_value in zip(series, trimmed)
                )

                if changed_count:
                    cleaned[column] = trimmed
                    actions.append(
                        CleaningAction(
                            action="trim_whitespace",
                            column_name=str(column),
                            rows_affected=changed_count,
                            details=(
                                f"Removed leading or trailing whitespace "
                                f"from {changed_count} values."
                            ),
                        )
                    )

    # 3. Fill missing values using configured replacements.
    _validate_columns(
        cleaned,
        list(config.fill_missing_values.keys()),
    )

    for column, fill_value in config.fill_missing_values.items():
        missing_count = int(cleaned[column].isna().sum())

        if missing_count:
            cleaned[column] = cleaned[column].fillna(fill_value)

            actions.append(
                CleaningAction(
                    action="fill_missing_values",
                    column_name=column,
                    rows_affected=missing_count,
                    details=(
                        f"Filled {missing_count} missing values "
                        f"with {fill_value!r}."
                    ),
                )
            )

    # 4. Drop rows with missing values in selected columns.
    _validate_columns(cleaned, config.drop_missing_rows)

    if config.drop_missing_rows:
        before_count = len(cleaned)

        cleaned = cleaned.dropna(
            subset=config.drop_missing_rows
        ).copy()

        removed_count = before_count - len(cleaned)

        if removed_count:
            actions.append(
                CleaningAction(
                    action="drop_missing_rows",
                    column_name=", ".join(config.drop_missing_rows),
                    rows_affected=removed_count,
                    details=(
                        f"Removed {removed_count} rows containing "
                        f"missing values in selected columns."
                    ),
                )
            )

    # 5. Remove duplicate rows only when requested.
    if config.drop_duplicates:
        duplicate_count = int(cleaned.duplicated().sum())

        if duplicate_count:
            cleaned = cleaned.drop_duplicates().copy()

            actions.append(
                CleaningAction(
                    action="drop_duplicates",
                    column_name=None,
                    rows_affected=duplicate_count,
                    details=(
                        f"Removed {duplicate_count} duplicate rows."
                    ),
                )
            )

    # 6. Convert data types when explicitly configured.
    _validate_columns(
        cleaned,
        list(config.type_conversions.keys()),
    )

    for column, target_type in config.type_conversions.items():
        original_type = str(cleaned[column].dtype)

        try:
            if target_type == "datetime":
                cleaned[column] = pd.to_datetime(
                    cleaned[column],
                    errors="raise",
                )
            elif target_type == "numeric":
                cleaned[column] = pd.to_numeric(
                    cleaned[column],
                    errors="raise",
                )
            else:
                cleaned[column] = cleaned[column].astype(target_type)
        except (TypeError, ValueError, OverflowError) as exc:
            raise ValueError(
                f"Could not convert column '{column}' "
                f"to {target_type}: {exc}"
            ) from exc

        new_type = str(cleaned[column].dtype)

        if original_type != new_type:
            actions.append(
                CleaningAction(
                    action="convert_data_type",
                    column_name=column,
                    rows_affected=int(cleaned[column].notna().sum()),
                    details=(
                        f"Changed data type from {original_type} "
                        f"to {new_type}."
                    ),
                )
            )

    # 7. Detect outliers without removing or changing any values.
    _validate_columns(cleaned, config.outlier_columns)

    for column in config.outlier_columns:
        if not pd.api.types.is_numeric_dtype(cleaned[column]):
            raise ValueError(
                f"Outlier detection requires a numerical column: '{column}'."
            )

        positions, lower_bound, upper_bound = _detect_outliers(
            cleaned[column]
        )

        outlier_flags[column] = positions

        actions.append(
            CleaningAction(
                action="flag_outliers",
                column_name=column,
                rows_affected=len(positions),
                details=(
                    f"Flagged {len(positions)} possible outliers "
                    f"using IQR bounds [{lower_bound}, {upper_bound}]. "
                    "No values were removed."
                ),
            )
        )

    return CleaningResult(
        dataframe=cleaned,
        actions=actions,
        outlier_flags=outlier_flags,
    )
