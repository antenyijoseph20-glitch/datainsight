
import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns


sns.set_theme(style="whitegrid", context="notebook")


def _validate_dataframe(dataframe: pd.DataFrame) -> None:
    """Validate that the input is a non-empty DataFrame."""

    if not isinstance(dataframe, pd.DataFrame):
        raise TypeError("Expected a pandas DataFrame.")

    if dataframe.empty:
        raise ValueError("Cannot generate a chart from an empty dataset.")


def _validate_column(
    dataframe: pd.DataFrame,
    column: str,
) -> None:
    """Validate that a requested column exists."""

    if column not in dataframe.columns:
        raise ValueError(
            f"Column '{column}' not found in dataset."
        )


def create_histogram(
    dataframe: pd.DataFrame,
    column: str,
    bins: int = 20,
) -> plt.Figure:
    """Create a histogram for a numerical column."""

    _validate_dataframe(dataframe)
    _validate_column(dataframe, column)

    if not pd.api.types.is_numeric_dtype(dataframe[column]):
        raise ValueError(
            f"Column '{column}' must contain numerical values."
        )

    if bins < 1:
        raise ValueError("Number of bins must be greater than zero.")

    values = dataframe[column].dropna()

    if values.empty:
        raise ValueError(
            f"Column '{column}' contains no usable numerical values."
        )

    figure, axis = plt.subplots(figsize=(10, 6))

    sns.histplot(
        data=values,
        bins=bins,
        kde=len(values) > 1,
        ax=axis,
    )

    axis.set_title(f"Distribution of {column.replace('_', ' ').title()}")
    axis.set_xlabel(column.replace("_", " ").title())
    axis.set_ylabel("Frequency")

    figure.tight_layout()

    return figure


def create_bar_chart(
    dataframe: pd.DataFrame,
    category_column: str,
    value_column: str,
    aggregation: str = "sum",
    top_n: int | None = None,
) -> plt.Figure:
    """Create a bar chart comparing categories."""

    _validate_dataframe(dataframe)
    _validate_column(dataframe, category_column)
    _validate_column(dataframe, value_column)

    if not pd.api.types.is_numeric_dtype(dataframe[value_column]):
        raise ValueError(
            f"Column '{value_column}' must contain numerical values."
        )

    if aggregation not in {"sum", "mean", "count"}:
        raise ValueError(
            "Aggregation must be 'sum', 'mean' or 'count'."
        )

    if top_n is not None and top_n < 1:
        raise ValueError("top_n must be greater than zero.")

    working_data = dataframe[
        [category_column, value_column]
    ].copy()

    working_data[value_column] = pd.to_numeric(
        working_data[value_column],
        errors="coerce",
    )

    if aggregation == "sum":
        grouped = working_data.groupby(
            category_column,
            dropna=False,
        )[value_column].sum(min_count=1)

    elif aggregation == "mean":
        grouped = working_data.groupby(
            category_column,
            dropna=False,
        )[value_column].mean()

    else:
        grouped = working_data.groupby(
            category_column,
            dropna=False,
        )[value_column].count()

    grouped = grouped.dropna().sort_values(ascending=False)

    if top_n is not None:
        grouped = grouped.head(top_n)

    if grouped.empty:
        raise ValueError("No usable values available for this chart.")

    figure, axis = plt.subplots(figsize=(10, 6))

    sns.barplot(
        x=grouped.index.map(str),
        y=grouped.values,
        ax=axis,
    )

    axis.set_title(
        f"{aggregation.title()} {value_column.replace('_', ' ').title()} "
        f"by {category_column.replace('_', ' ').title()}"
    )
    axis.set_xlabel(category_column.replace("_", " ").title())
    axis.set_ylabel(
        f"{aggregation.title()} "
        f"{value_column.replace('_', ' ').title()}"
    )

    axis.tick_params(axis="x", rotation=30)

    figure.tight_layout()

    return figure


def create_box_plot(
    dataframe: pd.DataFrame,
    column: str,
    category_column: str | None = None,
) -> plt.Figure:
    """Create a box plot to examine numerical distributions."""

    _validate_dataframe(dataframe)
    _validate_column(dataframe, column)

    if not pd.api.types.is_numeric_dtype(dataframe[column]):
        raise ValueError(
            f"Column '{column}' must contain numerical values."
        )

    if category_column is not None:
        _validate_column(dataframe, category_column)

    selected_columns = [column]

    if category_column is not None:
        selected_columns.append(category_column)

    working_data = dataframe[selected_columns].dropna(
        subset=[column]
    ).copy()

    if working_data.empty:
        raise ValueError(
            f"Column '{column}' contains no usable numerical values."
        )

    figure, axis = plt.subplots(figsize=(10, 6))

    sns.boxplot(
        data=working_data,
        x=category_column,
        y=column,
        ax=axis,
    )

    axis.set_title(
        f"Distribution of {column.replace('_', ' ').title()}"
    )
    axis.set_xlabel(
        category_column.replace("_", " ").title()
        if category_column else ""
    )
    axis.set_ylabel(column.replace("_", " ").title())

    if category_column is not None:
        axis.tick_params(axis="x", rotation=30)

    figure.tight_layout()

    return figure


def create_scatter_plot(
    dataframe: pd.DataFrame,
    x_column: str,
    y_column: str,
) -> plt.Figure:
    """Create a scatter plot comparing two numerical columns."""

    _validate_dataframe(dataframe)
    _validate_column(dataframe, x_column)
    _validate_column(dataframe, y_column)

    for column in [x_column, y_column]:
        if not pd.api.types.is_numeric_dtype(dataframe[column]):
            raise ValueError(
                f"Column '{column}' must contain numerical values."
            )

    working_data = dataframe[
        [x_column, y_column]
    ].dropna()

    if working_data.empty:
        raise ValueError(
            "No usable numerical values available for this chart."
        )

    figure, axis = plt.subplots(figsize=(10, 6))

    sns.scatterplot(
        data=working_data,
        x=x_column,
        y=y_column,
        ax=axis,
    )

    axis.set_title(
        f"{y_column.replace('_', ' ').title()} "
        f"versus {x_column.replace('_', ' ').title()}"
    )

    axis.set_xlabel(x_column.replace("_", " ").title())
    axis.set_ylabel(y_column.replace("_", " ").title())

    figure.tight_layout()

    return figure


def create_correlation_heatmap(
    dataframe: pd.DataFrame,
    method: str = "pearson",
) -> plt.Figure:
    """Create a heatmap showing numerical correlations."""

    _validate_dataframe(dataframe)

    if method not in {"pearson", "spearman", "kendall"}:
        raise ValueError(
            "Method must be 'pearson', 'spearman' or 'kendall'."
        )

    numeric_data = dataframe.select_dtypes(
        include="number"
    )

    if numeric_data.shape[1] < 2:
        raise ValueError(
            "At least two numerical columns are required."
        )

    correlation = numeric_data.corr(method=method)

    figure, axis = plt.subplots(figsize=(10, 8))

    sns.heatmap(
        correlation,
        annot=True,
        cmap="coolwarm",
        center=0,
        fmt=".2f",
        linewidths=0.5,
        ax=axis,
    )

    axis.set_title(
        f"Numerical Correlation Heatmap ({method.title()})"
    )

    figure.tight_layout()

    return figure
