
import pandas as pd
import pytest

from datainsight.data.cleaner import (
    CleaningConfig,
    clean_dataset,
)


def sample_dataframe():
    return pd.DataFrame({
        "Product Name": [" Laptop ", "Mouse", "Laptop", "Keyboard"],
        "Quantity": [2, 5, 2, 120],
        "Region": [" North ", None, "South", "West"],
        "Price": [450000, 12000, 450000, 18000],
    })


def test_cleaning_does_not_modify_original_data():
    dataframe = sample_dataframe()
    original = dataframe.copy(deep=True)

    clean_dataset(dataframe)

    pd.testing.assert_frame_equal(dataframe, original)


def test_default_configuration_preserves_data():
    dataframe = sample_dataframe()

    result = clean_dataset(dataframe)

    pd.testing.assert_frame_equal(result.dataframe, dataframe)
    assert result.actions == []
    assert result.outlier_flags == {}


def test_trim_whitespace():
    dataframe = sample_dataframe()

    result = clean_dataset(
        dataframe,
        CleaningConfig(trim_whitespace=True),
    )

    assert result.dataframe.loc[0, "Product Name"] == "Laptop"
    assert result.dataframe.loc[0, "Region"] == "North"

    assert any(
        action.action == "trim_whitespace"
        for action in result.actions
    )


def test_normalize_column_names():
    dataframe = sample_dataframe()

    result = clean_dataset(
        dataframe,
        CleaningConfig(normalize_column_names=True),
    )

    assert list(result.dataframe.columns) == [
        "product_name",
        "quantity",
        "region",
        "price",
    ]


def test_fill_missing_values():
    dataframe = sample_dataframe()

    result = clean_dataset(
        dataframe,
        CleaningConfig(
            fill_missing_values={"Region": "Unknown"}
        ),
    )

    assert result.dataframe["Region"].isna().sum() == 0
    assert result.dataframe.loc[1, "Region"] == "Unknown"


def test_drop_rows_with_missing_values():
    dataframe = sample_dataframe()

    result = clean_dataset(
        dataframe,
        CleaningConfig(drop_missing_rows=["Region"]),
    )

    assert len(result.dataframe) == 3
    assert result.dataframe["Region"].isna().sum() == 0


def test_remove_duplicates():
    dataframe = sample_dataframe()

    result = clean_dataset(
        dataframe,
        CleaningConfig(drop_duplicates=True),
    )

    assert len(result.dataframe) == 3
    assert not result.dataframe.duplicated().any()


def test_convert_column_to_numeric():
    dataframe = pd.DataFrame({
        "quantity": ["2", "5", "10"]
    })

    result = clean_dataset(
        dataframe,
        CleaningConfig(
            type_conversions={"quantity": "numeric"}
        ),
    )

    assert pd.api.types.is_numeric_dtype(
        result.dataframe["quantity"]
    )


def test_convert_column_to_datetime():
    dataframe = pd.DataFrame({
        "order_date": ["2026-01-01", "2026-01-02"]
    })

    result = clean_dataset(
        dataframe,
        CleaningConfig(
            type_conversions={"order_date": "datetime"}
        ),
    )

    assert pd.api.types.is_datetime64_any_dtype(
        result.dataframe["order_date"]
    )


def test_invalid_type_conversion_raises_error():
    dataframe = pd.DataFrame({
        "quantity": ["two", "five"]
    })

    with pytest.raises(ValueError):
        clean_dataset(
            dataframe,
            CleaningConfig(
                type_conversions={"quantity": "numeric"}
            ),
        )


def test_outlier_detection_flags_without_deleting():
    dataframe = pd.DataFrame({
        "quantity": [2, 3, 2, 4, 5, 120]
    })

    result = clean_dataset(
        dataframe,
        CleaningConfig(outlier_columns=["quantity"]),
    )

    assert len(result.dataframe) == len(dataframe)
    assert result.outlier_flags["quantity"] == [5]
    assert result.dataframe.loc[5, "quantity"] == 120


def test_unknown_column_raises_error():
    dataframe = sample_dataframe()

    with pytest.raises(ValueError):
        clean_dataset(
            dataframe,
            CleaningConfig(
                fill_missing_values={"Unknown": "Value"}
            ),
        )



def test_remove_duplicates():
    dataframe = sample_dataframe()

    # Add an exact copy of the first record.
    dataframe = pd.concat(
        [dataframe, dataframe.iloc[[0]]],
        ignore_index=True,
    )

    result = clean_dataset(
        dataframe,
        CleaningConfig(drop_duplicates=True),
    )

    assert len(dataframe) == 5
    assert len(result.dataframe) == 4
    assert not result.dataframe.duplicated().any()



def test_normalization_collision_is_rejected():
    dataframe = pd.DataFrame({
        "Product Name": ["Laptop"],
        "product-name": ["Mouse"],
    })

    with pytest.raises(ValueError):
        clean_dataset(
            dataframe,
            CleaningConfig(normalize_column_names=True),
        )


def test_duplicate_column_names_are_rejected():
    dataframe = pd.DataFrame(
        [[1, 2]],
        columns=["quantity", "quantity"],
    )

    with pytest.raises(ValueError):
        clean_dataset(dataframe)


def test_trim_whitespace_preserves_non_string_values():
    dataframe = pd.DataFrame({
        "mixed": [" Laptop ", 250, None, " Mouse "]
    })

    result = clean_dataset(
        dataframe,
        CleaningConfig(trim_whitespace=True),
    )

    assert result.dataframe.loc[0, "mixed"] == "Laptop"
    assert result.dataframe.loc[1, "mixed"] == 250
    assert pd.isna(result.dataframe.loc[2, "mixed"])
    assert result.dataframe.loc[3, "mixed"] == "Mouse"