
import pandas as pd
import pytest

from datainsight.data.validator import validate_dataset


def test_valid_dataset():
    dataframe = pd.DataFrame({
        "product": ["Laptop", "Mouse"],
        "quantity": [2, 5],
    })

    report = validate_dataset(dataframe)

    assert report.is_valid is True
    assert report.errors == []
    assert report.warnings == []


def test_empty_dataset():
    dataframe = pd.DataFrame()

    report = validate_dataset(dataframe)

    assert report.is_valid is False
    assert any("no columns" in error for error in report.errors)
    assert any("no records" in error for error in report.errors)


def test_blank_column_names():
    dataframe = pd.DataFrame(
        [["Laptop", 2]],
        columns=["product", " "],
    )

    report = validate_dataset(dataframe)

    assert report.is_valid is False
    assert any("Blank column names" in error for error in report.errors)


def test_duplicate_column_names():
    dataframe = pd.DataFrame(
        [["Laptop", "Mouse"]],
        columns=["product", "product"],
    )

    report = validate_dataset(dataframe)

    assert report.is_valid is False
    assert any("Duplicate column names" in error for error in report.errors)


def test_case_insensitive_duplicate_columns():
    dataframe = pd.DataFrame(
        [["Laptop", "Mouse"]],
        columns=["Product", " product "],
    )

    report = validate_dataset(dataframe)

    assert report.is_valid is False
    assert any("Duplicate column names" in error for error in report.errors)


def test_missing_values_are_reported_as_warnings():
    dataframe = pd.DataFrame({
        "product": ["Laptop", None],
        "quantity": [2, 5],
    })

    report = validate_dataset(dataframe)

    assert report.is_valid is True
    assert any("missing values" in warning for warning in report.warnings)


def test_duplicate_records_are_reported_as_warnings():
    dataframe = pd.DataFrame({
        "product": ["Laptop", "Laptop"],
        "quantity": [2, 2],
    })

    report = validate_dataset(dataframe)

    assert report.is_valid is True
    assert any("duplicate records" in warning for warning in report.warnings)


def test_completely_empty_columns_are_reported():
    dataframe = pd.DataFrame({
        "product": ["Laptop", "Mouse"],
        "region": [None, None],
    })

    report = validate_dataset(dataframe)

    assert report.is_valid is True
    assert any("Completely empty columns" in warning for warning in report.warnings)


def test_reject_non_dataframe_input():
    with pytest.raises(TypeError):
        validate_dataset(["Laptop", "Mouse"])


def test_validation_does_not_modify_original_data():
    dataframe = pd.DataFrame({
        "product": ["Laptop", None],
        "quantity": [2, 5],
    })

    original = dataframe.copy(deep=True)

    validate_dataset(dataframe)

    pd.testing.assert_frame_equal(dataframe, original)
