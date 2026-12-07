import csv
from io import BytesIO, StringIO
from pathlib import Path

from fastapi import HTTPException, status

from datainsight.data.loader import SUPPORTED_FORMATS, load_dataset
from datainsight.data.validator import validate_dataset
from datainsight.utils.exceptions import DataLoadError


class NamedBytesIO(BytesIO):
    """In-memory file object compatible with the existing dataset loader."""

    def __init__(self, contents: bytes, filename: str):
        super().__init__(contents)
        self.name = filename


def find_duplicate_csv_headers(contents: bytes) -> list[str]:
    """Detect duplicate CSV headers before pandas can rename them."""

    try:
        text = contents.decode("utf-8-sig")
    except UnicodeDecodeError:
        try:
            text = contents.decode("cp1252")
        except UnicodeDecodeError:
            return []

    try:
        reader = csv.reader(StringIO(text, newline=""))
        headers = next(reader, [])
    except csv.Error:
        return []

    seen = set()
    duplicates = []

    for header in headers:
        normalized = header.strip().casefold()

        if normalized in seen and normalized not in {
            item.casefold() for item in duplicates
        }:
            duplicates.append(header.strip())
        else:
            seen.add(normalized)

    return duplicates


def inspect_dataset(
    filename: str,
    contents: bytes,
    max_size_bytes: int,
) -> dict:
    """Load and validate an uploaded dataset without storing it."""

    if not filename or not filename.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="A filename is required.",
        )

    safe_filename = Path(filename.replace("\\", "/")).name

    if not safe_filename or safe_filename in {".", ".."}:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid filename.",
        )

    extension = Path(safe_filename).suffix.lower()

    if extension not in SUPPORTED_FORMATS:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="Unsupported file format. Upload a CSV or XLSX file.",
        )

    file_size = len(contents)

    if file_size == 0:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="The uploaded file is empty.",
        )

    if file_size > max_size_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_CONTENT_TOO_LARGE,
            detail=f"File exceeds the maximum allowed size of {max_size_bytes} bytes.",
        )

    duplicate_headers = (
        find_duplicate_csv_headers(contents)
        if extension == ".csv"
        else []
    )

    try:
        source = NamedBytesIO(contents, safe_filename)
        dataframe = load_dataset(source)
        validation = validate_dataset(dataframe)

    except DataLoadError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="The uploaded file could not be read as a valid dataset.",
        ) from exc

    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="The uploaded dataset could not be inspected.",
        ) from exc

    errors = list(validation.errors)

    if duplicate_headers:
        errors.append(
            "Duplicate column names: " + ", ".join(duplicate_headers)
        )

    return {
        "filename": safe_filename,
        "file_format": extension.lstrip("."),
        "file_size_bytes": file_size,
        "row_count": int(dataframe.shape[0]),
        "column_count": int(dataframe.shape[1]),
        "validation": {
            "is_valid": validation.is_valid and not duplicate_headers,
            "errors": errors,
            "warnings": validation.warnings,
        },
    }
