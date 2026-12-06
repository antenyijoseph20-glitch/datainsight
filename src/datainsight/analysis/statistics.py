
import pandas as pd


def calculate_numeric_statistics(
    dataframe: pd.DataFrame,
) -> pd.DataFrame:
    """
    Calculate descriptive statistics for numerical columns.

    Returns count, mean, standard deviation, minimum,
    quartiles, median and maximum.
    """

    if not isinstance(dataframe, pd.DataFrame):
        raise TypeError("Expected a pandas DataFrame.")

    numeric_data = dataframe.select_dtypes(include="number")

    if numeric_data.empty:
        return pd.DataFrame()

    statistics = numeric_data.describe().T

    statistics = statistics.rename(
        columns={
            "25%": "first_quartile",
            "50%": "median",
            "75%": "third_quartile",
        }
    )

    statistics = statistics.rename_axis("column_name")

    return statistics[
        [
            "count",
            "mean",
            "std",
            "min",
            "first_quartile",
            "median",
            "third_quartile",
            "max",
        ]
    ]


def calculate_categorical_statistics(
    dataframe: pd.DataFrame,
    columns: list[str] | None = None,
) -> dict[str, pd.DataFrame]:
    """
    Calculate frequency and percentage distributions
    for categorical columns.
    """

    if not isinstance(dataframe, pd.DataFrame):
        raise TypeError("Expected a pandas DataFrame.")

    if columns is None:
        columns = dataframe.select_dtypes(
            include=["object", "category", "string"]
        ).columns.tolist()

    missing_columns = [
        column for column in columns
        if column not in dataframe.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Columns not found in dataset: {missing_columns}"
        )

    results = {}


    for column in columns:
        frequencies = dataframe[column].value_counts(
            dropna=False
        )

        total = len(dataframe)

        percentages = (
            frequencies / total * 100
            if total > 0
            else frequencies.astype(float)
        )

        display_values = [
            "<MISSING>" if pd.isna(value) else str(value)
            for value in frequencies.index
        ]

        results[column] = pd.DataFrame({
            "value": display_values,
            "frequency": frequencies.values,
            "percentage": percentages.values,
        })


    return results


def _prepare_sales_data(
    dataframe: pd.DataFrame,
) -> pd.DataFrame:
    """
    Validate and prepare a copy of sales data.

    Missing discounts are treated as zero. Missing order IDs,
    quantities and unit prices are rejected.
    """

    if not isinstance(dataframe, pd.DataFrame):
        raise TypeError("Expected a pandas DataFrame.")

    required_columns = [
        "order_id",
        "quantity",
        "unit_price",
    ]

    missing_columns = [
        column for column in required_columns
        if column not in dataframe.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Required sales columns are missing: {missing_columns}"
        )

    sales_data = dataframe.copy(deep=True)

    if sales_data[required_columns].isna().any().any():
        raise ValueError(
            "Order IDs, quantities and unit prices "
            "must not contain missing values."
        )

    if sales_data["order_id"].astype(str).str.strip().eq("").any():
        raise ValueError("Order IDs must not be blank.")

    for column in ["quantity", "unit_price"]:
        try:
            sales_data[column] = pd.to_numeric(
                sales_data[column],
                errors="raise",
            )
        except (TypeError, ValueError) as exc:
            raise ValueError(
                f"Column '{column}' must contain numeric values."
            ) from exc

        if not pd.api.types.is_numeric_dtype(
            sales_data[column]
        ):
            raise ValueError(
                f"Column '{column}' must be numerical."
            )

        if not sales_data[column].map(
            lambda value: pd.notna(value) and value >= 0
        ).all():
            raise ValueError(
                f"Column '{column}' cannot contain negative or "
                "non-finite values."
            )

    if "discount" not in sales_data.columns:
        sales_data["discount"] = 0.0
    else:
        sales_data["discount"] = sales_data[
            "discount"
        ].fillna(0)

        try:
            sales_data["discount"] = pd.to_numeric(
                sales_data["discount"],
                errors="raise",
            )
        except (TypeError, ValueError) as exc:
            raise ValueError(
                "Discount values must be numeric."
            ) from exc

    if not sales_data["discount"].map(
        lambda value: (
            pd.notna(value)
            and 0 <= value <= 1
        )
    ).all():
        raise ValueError(
            "Discount values must be between 0 and 1."
        )

    sales_data["gross_sales"] = (
        sales_data["quantity"] * sales_data["unit_price"]
    )

    sales_data["discount_amount"] = (
        sales_data["gross_sales"] * sales_data["discount"]
    )

    sales_data["net_revenue"] = (
        sales_data["gross_sales"]
        - sales_data["discount_amount"]
    )

    return sales_data


def calculate_sales_metrics(
    dataframe: pd.DataFrame,
) -> dict[str, int | float]:
    """
    Calculate overall sales performance metrics.
    """

    sales_data = _prepare_sales_data(dataframe)

    total_orders = int(sales_data["order_id"].nunique())
    total_units = int(sales_data["quantity"].sum())

    gross_sales = float(sales_data["gross_sales"].sum())
    discount_amount = float(sales_data["discount_amount"].sum())
    net_revenue = float(sales_data["net_revenue"].sum())

    average_order_value = (
        net_revenue / total_orders
        if total_orders > 0
        else 0.0
    )

    return {
        "total_orders": total_orders,
        "total_units_sold": total_units,
        "gross_sales": gross_sales,
        "discount_amount": discount_amount,
        "net_revenue": net_revenue,
        "average_order_value": average_order_value,
    }


def analyze_sales_by_column(
    dataframe: pd.DataFrame,
    group_column: str,
) -> pd.DataFrame:
    """
    Analyze sales performance by a selected categorical column.

    Examples include product, category, region and payment method.
    """

    sales_data = _prepare_sales_data(dataframe)

    if group_column not in sales_data.columns:
        raise ValueError(
            f"Column '{group_column}' not found in dataset."
        )

    grouped = sales_data.groupby(
        group_column,
        dropna=False,
    )

    results = grouped.agg(
        total_orders=("order_id", "nunique"),
        total_units_sold=("quantity", "sum"),
        gross_sales=("gross_sales", "sum"),
        discount_amount=("discount_amount", "sum"),
        net_revenue=("net_revenue", "sum"),
    ).reset_index()

    results["average_order_value"] = (
        results["net_revenue"]
        / results["total_orders"].replace(0, float("nan"))
    )

    return results.sort_values(
        by="net_revenue",
        ascending=False,
    ).reset_index(drop=True)
