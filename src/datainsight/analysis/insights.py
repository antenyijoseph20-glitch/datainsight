
from dataclasses import dataclass

import pandas as pd

from datainsight.analysis.statistics import (
    analyze_sales_by_column,
    calculate_sales_metrics,
)


@dataclass
class BusinessInsight:
    """Represents one evidence-based business finding."""

    category: str
    title: str
    description: str
    metric_name: str
    metric_value: float | int | str
    importance: str = "normal"


def _format_currency(value: float) -> str:
    """Format a numeric value as Nigerian naira."""

    return f"₦{value:,.2f}"


def _create_performance_insight(
    dataframe: pd.DataFrame,
    column: str,
    label: str,
) -> list[BusinessInsight]:
    """Identify the highest and lowest revenue groups."""

    if column not in dataframe.columns:
        return []

    grouped = analyze_sales_by_column(dataframe, column)

    if grouped.empty:
        return []

    # Missing and blank labels must not be ranked as real groups.
    valid_groups = (
        grouped[column].notna()
        & grouped[column]
        .astype("string")
        .str.strip()
        .ne("")
        .fillna(False)
    )

    grouped = grouped.loc[valid_groups].reset_index(drop=True)

    if grouped.empty:
        return []

    insights = []

    highest = grouped.iloc[0]

    insights.append(
        BusinessInsight(
            category="sales_performance",
            title=f"Top-performing {label}",
            description=(
                f"{highest[column]} generated the highest "
                f"net revenue of "
                f"{_format_currency(highest['net_revenue'])}."
            ),
            metric_name="net_revenue",
            metric_value=float(highest["net_revenue"]),
            importance="high",
        )
    )

    lowest = grouped.iloc[-1]

    if len(grouped) > 1:
        insights.append(
            BusinessInsight(
                category="sales_performance",
                title=f"Lowest-performing {label}",
                description=(
                    f"{lowest[column]} generated the lowest "
                    f"net revenue of "
                    f"{_format_currency(lowest['net_revenue'])}."
                ),
                metric_name="net_revenue",
                metric_value=float(lowest["net_revenue"]),
            )
        )

    return insights


def generate_business_insights(
    dataframe: pd.DataFrame,
) -> list[BusinessInsight]:
    """
    Generate evidence-based business insights from sales data.

    The function does not modify the original DataFrame.
    """

    if not isinstance(dataframe, pd.DataFrame):
        raise TypeError("Expected a pandas DataFrame.")

    if dataframe.empty:
        return [
            BusinessInsight(
                category="data_quality",
                title="Empty dataset",
                description=(
                    "No business insights can be generated "
                    "because the dataset contains no rows."
                ),
                metric_name="row_count",
                metric_value=0,
                importance="high",
            )
        ]

    metrics = calculate_sales_metrics(dataframe)

    insights = []

    # Overall sales performance
    insights.append(
        BusinessInsight(
            category="sales_overview",
            title="Total net revenue",
            description=(
                f"The dataset records total net revenue of "
                f"{_format_currency(metrics['net_revenue'])}."
            ),
            metric_name="net_revenue",
            metric_value=metrics["net_revenue"],
            importance="high",
        )
    )

    insights.append(
        BusinessInsight(
            category="sales_overview",
            title="Average order value",
            description=(
                f"The average order value is "
                f"{_format_currency(metrics['average_order_value'])}."
            ),
            metric_name="average_order_value",
            metric_value=metrics["average_order_value"],
        )
    )

    # Product, region and category performance
    insights.extend(
        _create_performance_insight(
            dataframe,
            "product",
            "product",
        )
    )

    insights.extend(
        _create_performance_insight(
            dataframe,
            "region",
            "region",
        )
    )

    insights.extend(
        _create_performance_insight(
            dataframe,
            "category",
            "category",
        )
    )

    # Discount analysis
    gross_sales = metrics["gross_sales"]
    discount_amount = metrics["discount_amount"]

    discount_percentage = (
        discount_amount / gross_sales * 100
        if gross_sales > 0
        else 0.0
    )

    insights.append(
        BusinessInsight(
            category="discount_analysis",
            title="Discount impact",
            description=(
                f"Discounts total "
                f"{_format_currency(discount_amount)}, "
                f"representing {discount_percentage:.2f}% "
                f"of gross sales."
            ),
            metric_name="discount_percentage",
            metric_value=discount_percentage,
        )
    )

    # Data quality observations
    missing_values = int(dataframe.isna().sum().sum())
    duplicate_rows = int(dataframe.duplicated().sum())

    if missing_values > 0:
        insights.append(
            BusinessInsight(
                category="data_quality",
                title="Missing values detected",
                description=(
                    f"The dataset contains {missing_values} "
                    "missing values. Review them before "
                    "making final business decisions."
                ),
                metric_name="missing_values",
                metric_value=missing_values,
                importance="high",
            )
        )

    if duplicate_rows > 0:
        insights.append(
            BusinessInsight(
                category="data_quality",
                title="Duplicate records detected",
                description=(
                    f"The dataset contains {duplicate_rows} "
                    "duplicate rows. Review them to determine "
                    "whether they represent repeated records."
                ),
                metric_name="duplicate_rows",
                metric_value=duplicate_rows,
                importance="high",
            )
        )

    return insights
