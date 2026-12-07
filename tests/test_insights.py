
import pandas as pd
import pytest

from datainsight.analysis.insights import (
    BusinessInsight,
    generate_business_insights,
)


def sample_sales_data():
    return pd.DataFrame({
        "order_id": ["O001", "O002", "O003", "O003"],
        "product": ["Laptop", "Mouse", "Keyboard", "Mouse"],
        "category": [
            "Electronics",
            "Accessories",
            "Accessories",
            "Accessories",
        ],
        "region": ["North", "South", "North", "North"],
        "quantity": [2, 5, 3, 2],
        "unit_price": [1000, 200, 500, 200],
        "discount": [0.10, 0.0, 0.05, 0.0],
    })


def test_generate_business_insights():
    result = generate_business_insights(sample_sales_data())

    assert isinstance(result, list)
    assert len(result) > 0
    assert all(isinstance(item, BusinessInsight) for item in result)


def test_total_net_revenue_insight():
    result = generate_business_insights(sample_sales_data())

    insight = next(
        item for item in result
        if item.title == "Total net revenue"
    )

    assert insight.metric_value == 4625.0
    assert insight.category == "sales_overview"


def test_average_order_value_insight():
    result = generate_business_insights(sample_sales_data())

    insight = next(
        item for item in result
        if item.title == "Average order value"
    )

    assert insight.metric_value == pytest.approx(4625 / 3)


def test_top_performing_product():
    result = generate_business_insights(sample_sales_data())

    insight = next(
        item for item in result
        if item.title == "Top-performing product"
    )

    assert "Laptop" in insight.description
    assert insight.metric_value == 1800.0


def test_top_performing_region():
    result = generate_business_insights(sample_sales_data())

    insight = next(
        item for item in result
        if item.title == "Top-performing region"
    )

    assert "North" in insight.description
    assert insight.metric_value == 3625.0


def test_top_performing_category():
    result = generate_business_insights(sample_sales_data())

    insight = next(
        item for item in result
        if item.title == "Top-performing category"
    )

    assert "Accessories" in insight.description
    assert insight.metric_value == 2825.0


def test_discount_analysis():
    result = generate_business_insights(sample_sales_data())

    insight = next(
        item for item in result
        if item.title == "Discount impact"
    )

    assert insight.metric_value == pytest.approx(
        275 / 4900 * 100
    )


def test_missing_values_are_reported():
    dataframe = sample_sales_data()
    dataframe.loc[0, "region"] = None

    result = generate_business_insights(dataframe)

    insight = next(
        item for item in result
        if item.title == "Missing values detected"
    )

    assert insight.metric_value == 1
    assert insight.importance == "high"


def test_duplicate_rows_are_reported():
    dataframe = sample_sales_data()

    dataframe = pd.concat(
        [dataframe, dataframe.iloc[[0]]],
        ignore_index=True,
    )

    result = generate_business_insights(dataframe)

    insight = next(
        item for item in result
        if item.title == "Duplicate records detected"
    )

    assert insight.metric_value == 1
    assert insight.importance == "high"


def test_empty_dataset_returns_empty_dataset_insight():
    dataframe = pd.DataFrame()

    result = generate_business_insights(dataframe)

    assert len(result) == 1
    assert result[0].title == "Empty dataset"
    assert result[0].metric_value == 0


def test_missing_optional_group_columns_are_supported():
    dataframe = pd.DataFrame({
        "order_id": ["O001", "O002"],
        "quantity": [2, 3],
        "unit_price": [100, 200],
    })

    result = generate_business_insights(dataframe)

    titles = [item.title for item in result]

    assert "Total net revenue" in titles
    assert "Discount impact" in titles
    assert "Top-performing product" not in titles


def test_insights_do_not_modify_original_dataset():
    dataframe = sample_sales_data()
    original = dataframe.copy(deep=True)

    generate_business_insights(dataframe)

    pd.testing.assert_frame_equal(dataframe, original)


def test_invalid_input_raises_type_error():
    with pytest.raises(TypeError):
        generate_business_insights(["invalid", "data"])


def test_missing_region_is_excluded_from_performance_rankings():
    dataframe = sample_sales_data()
    dataframe.loc[0, "region"] = None

    result = generate_business_insights(dataframe)

    top_region = next(
        item for item in result
        if item.title == "Top-performing region"
    )

    lowest_region = next(
        item for item in result
        if item.title == "Lowest-performing region"
    )

    assert "North" in top_region.description
    assert "South" in lowest_region.description
    assert "nan" not in top_region.description.lower()
    assert "nan" not in lowest_region.description.lower()


def test_blank_region_is_excluded_from_performance_rankings():
    dataframe = sample_sales_data()
    dataframe.loc[0, "region"] = "   "

    result = generate_business_insights(dataframe)

    top_region = next(
        item for item in result
        if item.title == "Top-performing region"
    )

    lowest_region = next(
        item for item in result
        if item.title == "Lowest-performing region"
    )

    assert "North" in top_region.description
    assert "South" in lowest_region.description
