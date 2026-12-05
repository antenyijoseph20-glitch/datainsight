
from dataclasses import dataclass, field

import pandas as pd


@dataclass
class ValidationReport:
    """Structured results from dataset validation."""

    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    @property
    def is_valid(self) -> bool:
        """Return True when no validation errors exist."""
        return len(self.errors) == 0


def validate_dataset(dataframe: pd.DataFrame) -> ValidationReport:
    """
    Check the structure and basic data quality of a DataFrame.

    This function does not modify the original dataset.

    Parameters
    ----------
    dataframe:
        Dataset to validate.

    Returns
    -------
    ValidationReport
        Errors and warnings identified during validation.
    """

    if not isinstance(dataframe, pd.DataFrame):
        raise TypeError("Expected a pandas DataFrame.")

    report = ValidationReport()

    # Check whether the dataset contains columns.
    if len(dataframe.columns) == 0:
        report.errors.append("The dataset contains no columns.")

    # Check whether the dataset contains records.
    if len(dataframe.index) == 0:
        report.errors.append("The dataset contains no records.")

    # Check for blank column names.
    blank_columns = [
        index
        for index, column in enumerate(dataframe.columns)
        if isinstance(column, str) and not column.strip()
    ]

    if blank_columns:
        report.errors.append(
            f"Blank column names found at positions: {blank_columns}."
        )

    # Check for duplicate column names.
    normalized_names = [
        str(column).strip().casefold()
        for column in dataframe.columns
        if not isinstance(column, str) or column.strip()
    ]

    seen = set()
    duplicates = set()

    for column in normalized_names:
        if column in seen:
            duplicates.add(column)
        seen.add(column)

    if duplicates:
        report.errors.append(
            f"Duplicate column names found: {sorted(duplicates)}."
        )

    # Stop further checks when the dataset structure is invalid.
    if report.errors:
        return report

    # Check for missing values.
    missing_values = int(dataframe.isna().sum().sum())

    if missing_values:
        report.warnings.append(
            f"The dataset contains {missing_values} missing values."
        )

    # Check for duplicate records.
    duplicate_records = int(dataframe.duplicated().sum())

    if duplicate_records:
        report.warnings.append(
            f"The dataset contains {duplicate_records} duplicate records."
        )

    # Check for columns containing only missing values.
    empty_columns = [
        str(column)
        for column in dataframe.columns
        if dataframe[column].isna().all()
    ]

    if empty_columns:
        report.warnings.append(
            f"Completely empty columns found: {empty_columns}."
        )

    return report
