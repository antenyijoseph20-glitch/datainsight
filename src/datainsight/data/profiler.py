
from dataclasses import dataclass

import pandas as pd


@dataclass
class DatasetOverview:
    """General information about a dataset."""

    total_rows: int
    total_columns: int
    duplicate_rows: int
    memory_usage_bytes: int


@dataclass
class ColumnProfile:
    """Information about individual dataset columns."""

    column_name: str
    data_type: str
    non_null_count: int
    missing_count: int
    missing_percentage: float
    unique_values: int


@dataclass
class NumericalSummary:
    """Descriptive statistics for numerical columns."""

    column_name: str
    count: int
    mean: float
    median: float
    standard_deviation: float
    minimum: float
    maximum: float
    first_quartile: float
    third_quartile: float


@dataclass
class CategoricalSummary:
    """Frequency information for categorical columns."""

    column_name: str
    unique_values: int
    most_frequent_value: str | None
    most_frequent_count: int


@dataclass
class DataProfile:
    """Complete structured profiling result."""

    overview: DatasetOverview
    columns: list[ColumnProfile]
    numerical_summaries: list[NumericalSummary]
    categorical_summaries: list[CategoricalSummary]


def profile_dataset(dataframe: pd.DataFrame) -> DataProfile:
    """
    Generate a comprehensive, read-only profile of a DataFrame.

    The function does not modify the original dataset.
    """

    if not isinstance(dataframe, pd.DataFrame):
        raise TypeError("Expected a pandas DataFrame.")

    total_rows, total_columns = dataframe.shape

    overview = DatasetOverview(
        total_rows=total_rows,
        total_columns=total_columns,
        duplicate_rows=int(dataframe.duplicated().sum()),
        memory_usage_bytes=int(
            dataframe.memory_usage(deep=True).sum()
        ),
    )

    column_profiles = []

    for column in dataframe.columns:
        series = dataframe[column]

        missing_count = int(series.isna().sum())

        missing_percentage = (
            (missing_count / total_rows) * 100
            if total_rows > 0
            else 0.0
        )

        column_profiles.append(
            ColumnProfile(
                column_name=str(column),
                data_type=str(series.dtype),
                non_null_count=int(series.count()),
                missing_count=missing_count,
                missing_percentage=round(missing_percentage, 2),
                unique_values=int(series.nunique()),
            )
        )

    numerical_summaries = []

    numerical_columns = dataframe.select_dtypes(
        include="number"
    )

    for column in numerical_columns.columns:
        series = numerical_columns[column]

        numerical_summaries.append(
            NumericalSummary(
                column_name=str(column),
                count=int(series.count()),
                mean=float(series.mean()),
                median=float(series.median()),
                standard_deviation=float(series.std()),
                minimum=float(series.min()),
                maximum=float(series.max()),
                first_quartile=float(series.quantile(0.25)),
                third_quartile=float(series.quantile(0.75)),
            )
        )

    categorical_summaries = []

    categorical_columns = dataframe.select_dtypes(
        include=["object", "category", "string"]
    )

    for column in categorical_columns.columns:
        series = categorical_columns[column].dropna()

        value_counts = series.value_counts()

        most_frequent_value = (
            str(value_counts.index[0])
            if not value_counts.empty
            else None
        )

        most_frequent_count = (
            int(value_counts.iloc[0])
            if not value_counts.empty
            else 0
        )

        categorical_summaries.append(
            CategoricalSummary(
                column_name=str(column),
                unique_values=int(series.nunique()),
                most_frequent_value=most_frequent_value,
                most_frequent_count=most_frequent_count,
            )
        )

    return DataProfile(
        overview=overview,
        columns=column_profiles,
        numerical_summaries=numerical_summaries,
        categorical_summaries=categorical_summaries,
    )
