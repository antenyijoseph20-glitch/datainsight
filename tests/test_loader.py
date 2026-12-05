
import pandas as pd
import pytest

from datainsight.data.loader import load_dataset
from datainsight.utils.exceptions import (
    DataLoadError,
    UnsupportedFileTypeError,
)


def test_load_csv(tmp_path):
    file_path = tmp_path / "sales.csv"

    file_path.write_text(
        "product,quantity\nLaptop,2\nMouse,5\n",
        encoding="utf-8",
    )

    dataframe = load_dataset(file_path)

    assert dataframe.shape == (2, 2)
    assert list(dataframe.columns) == ["product", "quantity"]
    assert dataframe.iloc[0]["product"] == "Laptop"


def test_load_excel(tmp_path):
    file_path = tmp_path / "sales.xlsx"

    original = pd.DataFrame({
        "product": ["Laptop", "Mouse"],
        "quantity": [2, 5],
    })

    original.to_excel(file_path, index=False)

    dataframe = load_dataset(file_path)

    assert dataframe.shape == (2, 2)
    assert dataframe.iloc[1]["product"] == "Mouse"


def test_reject_unsupported_file(tmp_path):
    file_path = tmp_path / "sales.txt"
    file_path.write_text("Some data")

    with pytest.raises(UnsupportedFileTypeError):
        load_dataset(file_path)


def test_reject_empty_dataset(tmp_path):
    file_path = tmp_path / "empty.csv"
    file_path.write_text("product,quantity\n")

    with pytest.raises(DataLoadError):
        load_dataset(file_path)


def test_reject_corrupted_csv(tmp_path):
    file_path = tmp_path / "corrupted.csv"
    file_path.write_bytes(b"\x00\x01\x02")

    with pytest.raises(DataLoadError):
        load_dataset(file_path)
