import logging
from dataclasses import replace

from fastapi import HTTPException, status
import pandas as pd

from datainsight.data.cleaner import (
    CleaningConfig,
    CleaningResult,
    clean_dataset,
)
from datainsight.data.loader import load_dataset
from datainsight.data.profiler import profile_dataset
from datainsight.data.validator import validate_dataset
from datainsight.reporting.report_generator import (
    generate_data_quality_report,
)
from datainsight.utils.exceptions import DataLoadError

from backend.app.services.dataset import NamedBytesIO


logger = logging.getLogger(__name__)


def _load_dataframe(contents: bytes, filename: str) -> pd.DataFrame:
    try:
        return load_dataset(NamedBytesIO(contents, filename))
    except DataLoadError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="The stored dataset could not be processed.",
        ) from exc


def clean_stored_dataset(
    contents: bytes,
    filename: str,
    config: CleaningConfig,
) -> tuple[int, CleaningResult]:
    """Clean an in-memory copy of a stored dataset."""

    dataframe = _load_dataframe(contents, filename)
    original_rows = len(dataframe)

    try:
        if config.normalize_column_names:
            normalization = clean_dataset(
                dataframe,
                CleaningConfig(normalize_column_names=True),
            )
            column_names = dict(
                zip(dataframe.columns, normalization.dataframe.columns)
            )
            remapped_config = replace(
                config,
                normalize_column_names=False,
                fill_missing_values={
                    column_names.get(column, column): value
                    for column, value in config.fill_missing_values.items()
                },
                drop_missing_rows=[
                    column_names.get(column, column)
                    for column in config.drop_missing_rows
                ],
                type_conversions={
                    column_names.get(column, column): value
                    for column, value in config.type_conversions.items()
                },
                outlier_columns=[
                    column_names.get(column, column)
                    for column in config.outlier_columns
                ],
            )
            result = clean_dataset(
                normalization.dataframe,
                remapped_config,
            )
            result.actions = normalization.actions + result.actions
        else:
            result = clean_dataset(dataframe, config)
    except (ValueError, TypeError, OverflowError) as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(exc),
        ) from exc

    return original_rows, result


def generate_stored_dataset_report(
    contents: bytes,
    filename: str,
) -> str:
    """Generate a quality report for a stored dataset."""

    dataframe = _load_dataframe(contents, filename)

    try:
        return generate_data_quality_report(
            profile_dataset(dataframe),
            validate_dataset(dataframe),
            dataset_name=filename,
        )
    except Exception as exc:
        logger.exception("Report generation failed for %s", filename)
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="The report could not be generated for this dataset.",
        ) from exc
