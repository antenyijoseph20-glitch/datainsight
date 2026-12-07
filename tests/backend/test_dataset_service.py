import pandas as pd
import pytest
from fastapi import HTTPException

from backend.app.services.dataset import inspect_dataset


def test_inspect_valid_csv():
    contents = b"product,quantity\nLaptop,2\nMouse,5\n"

    result = inspect_dataset(
        filename="sales.csv",
        contents=contents,
        max_size_bytes=1024,
    )

    assert result["filename"] == "sales.csv"
    assert result["file_format"] == "csv"
    assert result["file_size_bytes"] == len(contents)
    assert result["row_count"] == 2
    assert result["column_count"] == 2
    assert result["validation"]["is_valid"] is True


def test_inspect_filename_with_path():
    result = inspect_dataset(
        filename="../../sales.csv",
        contents=b"product,quantity\nLaptop,2\n",
        max_size_bytes=1024,
    )

    assert result["filename"] == "sales.csv"


def test_reject_unsupported_file():
    with pytest.raises(HTTPException) as exc:
        inspect_dataset("sales.txt", b"some data", 1024)

    assert exc.value.status_code == 415


def test_reject_empty_file():
    with pytest.raises(HTTPException) as exc:
        inspect_dataset("sales.csv", b"", 1024)

    assert exc.value.status_code == 422


def test_reject_oversized_file():
    with pytest.raises(HTTPException) as exc:
        inspect_dataset("sales.csv", b"a,b\n1,2\n", 3)

    assert exc.value.status_code == 413


def test_reject_corrupted_dataset():
    with pytest.raises(HTTPException) as exc:
        inspect_dataset("sales.csv", b"\x00\x01\x02", 1024)

    assert exc.value.status_code == 422


def test_validation_errors_are_returned_without_discarding_dataset():
    contents = b"product,product\nLaptop,Mouse\n"

    result = inspect_dataset(
        filename="duplicate-columns.csv",
        contents=contents,
        max_size_bytes=1024,
    )

    assert result["row_count"] == 1
    assert result["validation"]["is_valid"] is False
    assert any(
        "Duplicate column names" in error
        for error in result["validation"]["errors"]
    )


def test_validation_warnings_are_preserved():
    contents = b"product,quantity\nLaptop,2\nLaptop,2\n"

    result = inspect_dataset(
        filename="duplicates.csv",
        contents=contents,
        max_size_bytes=1024,
    )

    assert result["validation"]["is_valid"] is True
    assert result["validation"]["warnings"]


def test_inspection_does_not_modify_uploaded_contents():
    contents = b"product,quantity\nLaptop,2\n"
    original = contents[:]

    inspect_dataset("sales.csv", contents, 1024)

    assert contents == original


def test_duplicate_csv_headers_are_detected_before_pandas_renames_them():
    contents = b"product,product\nLaptop,Mouse\n"

    result = inspect_dataset(
        filename="duplicate-columns.csv",
        contents=contents,
        max_size_bytes=1024,
    )

    assert result["validation"]["is_valid"] is False
    assert any(
        "Duplicate column names" in error
        for error in result["validation"]["errors"]
    )


def test_case_insensitive_duplicate_csv_headers_are_detected():
    contents = b"Product, product \nLaptop,Mouse\n"

    result = inspect_dataset(
        filename="duplicate-columns.csv",
        contents=contents,
        max_size_bytes=1024,
    )

    assert result["validation"]["is_valid"] is False
