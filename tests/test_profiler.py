
import pandas as pd
import pytest

from datainsight.data.profiler import profile_dataset


def sample_dataframe():
    return pd.DataFrame({
        "product": ["Laptop", "Mouse", "Laptop", None],
        "quantity": [2, 5, 2, 3],
        "unit_price": [450000, 12000, 450000, 18000],
    })


def test_dataset_overview():
    profile = profile_dataset(sample_dataframe())

    assert profile.overview.total_rows == 4
    assert profile.overview.total_columns == 3
    assert profile.overview.duplicate_rows == 1
    assert profile.overview.memory_usage_bytes > 0


def test_column_profiles():
    profile = profile_dataset(sample_dataframe())

    product_profile = next(
        item for item in profile.columns
        if item.column_name == "product"
    )

    assert product_profile.missing_count == 1
    assert product_profile.non_null_count == 3
    assert product_profile.missing_percentage == 25.0
    assert product_profile.unique_values == 2


def test_numerical_summaries():
    profile = profile_dataset(sample_dataframe())

    quantity = next(
        item for item in profile.numerical_summaries
        if item.column_name == "quantity"
    )

    assert quantity.count == 4
    assert quantity.mean == 3.0
    assert quantity.median == 2.5
    assert quantity.minimum == 2.0
    assert quantity.maximum == 5.0


def test_categorical_summaries():
    profile = profile_dataset(sample_dataframe())

    product = next(
        item for item in profile.categorical_summaries
        if item.column_name == "product"
    )

    assert product.unique_values == 2
    assert product.most_frequent_value == "Laptop"
    assert product.most_frequent_count == 2


def test_empty_dataframe():
    profile = profile_dataset(pd.DataFrame())

    assert profile.overview.total_rows == 0
    assert profile.overview.total_columns == 0
    assert profile.columns == []
    assert profile.numerical_summaries == []
    assert profile.categorical_summaries == []


def test_reject_non_dataframe():
    with pytest.raises(TypeError):
        profile_dataset(["Laptop", "Mouse"])


def test_profiling_does_not_modify_original_data():
    dataframe = sample_dataframe()
    original = dataframe.copy(deep=True)

    profile_dataset(dataframe)

    pd.testing.assert_frame_equal(dataframe, original)
