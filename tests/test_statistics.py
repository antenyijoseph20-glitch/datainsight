
import pandas as pd
import pytest

from datainsight.data.loader import load_dataset
from datainsight.analysis.statistics import (
    calculate_numeric_statistics,
    calculate_categorical_statistics,
    calculate_sales_metrics,
    analyze_sales_by_column,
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


def test_numeric_statistics():
    dataframe = pd.DataFrame({
        "quantity": [2, 4, 6, 8],
        "price": [100, 200, 300, 400],
        "product": ["A", "B", "C", "D"],
    })

    result = calculate_numeric_statistics(dataframe)

    assert result.loc["quantity", "mean"] == 5.0
    assert result.loc["quantity", "median"] == 5.0
    assert result.loc["quantity", "min"] == 2
    assert result.loc["quantity", "max"] == 8


def test_numeric_statistics_without_numeric_columns():
    dataframe = pd.DataFrame({
        "product": ["Laptop", "Mouse"]
    })

    result = calculate_numeric_statistics(dataframe)

    assert result.empty


def test_categorical_statistics():
    dataframe = pd.DataFrame({
        "region": ["North", "South", "North", "West"]
    })

    result = calculate_categorical_statistics(dataframe)

    region_stats = result["region"]

    north = region_stats[
        region_stats["value"] == "North"
    ].iloc[0]

    assert north["frequency"] == 2
    assert north["percentage"] == 50.0


def test_categorical_statistics_include_missing_values():
    dataframe = pd.DataFrame({
        "region": ["North", None, "South", None]
    })

    result = calculate_categorical_statistics(dataframe)

    region_stats = result["region"]

    missing = region_stats[
        region_stats["value"] == "<MISSING>"
    ].iloc[0]

    assert missing["frequency"] == 2
    assert missing["percentage"] == 50.0


def test_categorical_statistics_selected_columns():
    dataframe = pd.DataFrame({
        "region": ["North", "South"],
        "payment_method": ["Cash", "Card"],
    })

    result = calculate_categorical_statistics(
        dataframe,
        columns=["region"],
    )

    assert list(result.keys()) == ["region"]


def test_unknown_categorical_column_raises_error():
    dataframe = pd.DataFrame({
        "region": ["North", "South"]
    })

    with pytest.raises(ValueError):
        calculate_categorical_statistics(
            dataframe,
            columns=["unknown"],
        )


def test_sales_metrics():
    result = calculate_sales_metrics(sample_sales_data())

    assert result["total_orders"] == 3
    assert result["total_units_sold"] == 12
    assert result["gross_sales"] == 4900.0
    assert result["discount_amount"] == 275.0
    assert result["net_revenue"] == 4625.0
    assert result["average_order_value"] == pytest.approx(
        4625 / 3
    )


def test_missing_discount_is_treated_as_zero():
    dataframe = sample_sales_data()
    dataframe.loc[0, "discount"] = None

    result = calculate_sales_metrics(dataframe)

    assert result["net_revenue"] == 4825.0


def test_sales_metrics_without_discount_column():
    dataframe = sample_sales_data().drop(columns=["discount"])

    result = calculate_sales_metrics(dataframe)

    assert result["net_revenue"] == 4900.0


def test_missing_required_sales_column_raises_error():
    dataframe = sample_sales_data().drop(columns=["quantity"])

    with pytest.raises(ValueError):
        calculate_sales_metrics(dataframe)


def test_missing_order_id_raises_error():
    dataframe = sample_sales_data()
    dataframe.loc[0, "order_id"] = None

    with pytest.raises(ValueError):
        calculate_sales_metrics(dataframe)


def test_invalid_discount_raises_error():
    dataframe = sample_sales_data()
    dataframe.loc[0, "discount"] = 1.5

    with pytest.raises(ValueError):
        calculate_sales_metrics(dataframe)


def test_negative_quantity_raises_error():
    dataframe = sample_sales_data()
    dataframe.loc[0, "quantity"] = -2

    with pytest.raises(ValueError):
        calculate_sales_metrics(dataframe)


def test_sales_analysis_by_region():
    result = analyze_sales_by_column(
        sample_sales_data(),
        "region",
    )

    north = result[
        result["region"] == "North"
    ].iloc[0]

    assert north["total_orders"] == 2
    assert north["total_units_sold"] == 7
    assert north["net_revenue"] == 3625.0


def test_sales_analysis_by_product():
    result = analyze_sales_by_column(
        sample_sales_data(),
        "product",
    )

    assert result.iloc[0]["product"] == "Laptop"
    assert result.iloc[0]["net_revenue"] == 1800.0


def test_unknown_sales_group_column_raises_error():
    with pytest.raises(ValueError):
        analyze_sales_by_column(
            sample_sales_data(),
            "unknown",
        )


def test_sales_calculation_does_not_modify_original_data():
    dataframe = sample_sales_data()
    original = dataframe.copy(deep=True)

    calculate_sales_metrics(dataframe)

    pd.testing.assert_frame_equal(dataframe, original)


def test_statistics_on_actual_customer_sales_dataset():
    dataframe = load_dataset(
        "data/sample/customer_sales.csv"
    )

    result = calculate_sales_metrics(dataframe)

    assert result["total_orders"] == 20
    assert result["total_units_sold"] == 187
    assert result["gross_sales"] == 3994500.0
    assert result["discount_amount"] == 149150.0
    assert result["net_revenue"] == 3845350.0
    assert result["average_order_value"] == 192267.5
