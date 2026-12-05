
from pathlib import Path
from typing import BinaryIO

import pandas as pd

from datainsight.utils.exceptions import (
    DataLoadError,
    UnsupportedFileTypeError,
)


SUPPORTED_FORMATS = {".csv", ".xlsx"}


def load_dataset(source: str | Path | BinaryIO) -> pd.DataFrame:
    """
    Load a CSV or Excel (.xlsx) dataset into a pandas DataFrame.

    Parameters
    ----------
    source:
        File path or file-like object containing the dataset.

    Returns
    -------
    pd.DataFrame
        Loaded dataset.

    Raises
    ------
    UnsupportedFileTypeError:
        If the file extension is not supported.
    DataLoadError:
        If the dataset is empty, corrupted, or cannot be read.
    """

    filename = getattr(source, "name", source)

    if not isinstance(filename, (str, Path)):
        raise DataLoadError(
            "Unable to determine the dataset filename."
        )

    file_extension = Path(filename).suffix.lower()

    if file_extension not in SUPPORTED_FORMATS:
        raise UnsupportedFileTypeError(
            f"Unsupported file format: {file_extension or 'unknown'}. "
            "Please upload a CSV or XLSX file."
        )

    try:
        if file_extension == ".csv":
            try:
                if hasattr(source, "seek"):
                    source.seek(0)

                dataframe = pd.read_csv(
                    source,
                    encoding="utf-8-sig",
                )

            except UnicodeDecodeError:
                if hasattr(source, "seek"):
                    source.seek(0)

                dataframe = pd.read_csv(
                    source,
                    encoding="cp1252",
                )

        else:
            if hasattr(source, "seek"):
                source.seek(0)

            dataframe = pd.read_excel(
                source,
                engine="openpyxl",
            )

        if dataframe.empty:
            raise DataLoadError(
                "The uploaded dataset contains no records."
            )

        return dataframe

    except DataLoadError:
        raise

    except Exception as exc:
        raise DataLoadError(
            f"Unable to load dataset '{Path(filename).name}': {exc}"
        ) from exc
