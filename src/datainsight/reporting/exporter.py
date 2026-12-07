
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from matplotlib.figure import Figure


def _prepare_destination(destination: str | Path) -> Path:
    """Validate a destination and create its parent directory."""
    if not isinstance(destination, (str, Path)):
        raise TypeError("destination must be a string or Path.")

    path = Path(destination)

    if not path.name:
        raise ValueError("destination must include a filename.")

    path.parent.mkdir(parents=True, exist_ok=True)

    return path


def _json_serializer(value: Any) -> Any:
    """Convert common NumPy and Pandas values into JSON-compatible values."""
    if isinstance(value, (float, np.floating)):
        return float(value) if np.isfinite(value) else None

    if isinstance(value, np.integer):
        return int(value)

    if isinstance(value, np.ndarray):
        return normalize_json_values(value.tolist())

    if isinstance(value, np.bool_):
        return bool(value)

    if isinstance(value, np.datetime64):
        return str(value)

    if isinstance(value, pd.Timestamp):
        return value.isoformat()

    if value is pd.NA or value is pd.NaT:
        return None

    raise TypeError(
        f"Object of type {type(value).__name__} is not JSON serializable."
    )


def normalize_json_values(value: Any) -> Any:
    """Recursively normalize nested values before JSON serialization."""
    if isinstance(value, dict):
        return {
            key: normalize_json_values(item)
            for key, item in value.items()
        }

    if isinstance(value, (list, tuple)):
        return [normalize_json_values(item) for item in value]

    if isinstance(value, np.ndarray):
        return normalize_json_values(value.tolist())

    if isinstance(value, (float, np.floating)):
        return float(value) if np.isfinite(value) else None

    if isinstance(value, np.integer):
        return int(value)

    if isinstance(value, np.bool_):
        return bool(value)

    if isinstance(value, np.datetime64):
        return str(value)

    if isinstance(value, pd.Timestamp):
        return value.isoformat()

    if value is pd.NA or value is pd.NaT:
        return None

    return value


def export_dataframe_csv(
    dataframe: pd.DataFrame,
    destination: str | Path,
) -> Path:
    """Export a DataFrame to a CSV file."""
    if not isinstance(dataframe, pd.DataFrame):
        raise TypeError("dataframe must be a pandas DataFrame.")

    path = _prepare_destination(destination)

    if path.suffix.lower() != ".csv":
        raise ValueError("CSV export requires a .csv destination.")

    dataframe.to_csv(path, index=False)

    return path


def export_statistics_json(
    statistics: dict,
    destination: str | Path,
) -> Path:
    """Export statistics and metrics to a JSON file."""
    if not isinstance(statistics, dict):
        raise TypeError("statistics must be a dictionary.")

    path = _prepare_destination(destination)

    if path.suffix.lower() != ".json":
        raise ValueError("JSON export requires a .json destination.")

    normalized_statistics = normalize_json_values(statistics)

    with path.open("w", encoding="utf-8") as file:
        json.dump(
            normalized_statistics,
            file,
            indent=4,
            ensure_ascii=False,
            default=_json_serializer,
            allow_nan=False,
        )

    return path


def export_report(
    content: str,
    destination: str | Path,
) -> Path:
    """Export report content to Markdown or HTML."""
    if not isinstance(content, str):
        raise TypeError("content must be a string.")

    path = _prepare_destination(destination)

    supported_formats = {".md", ".html", ".htm"}

    if path.suffix.lower() not in supported_formats:
        raise ValueError(
            "Report export supports .md, .html, and .htm files."
        )

    path.write_text(content, encoding="utf-8")

    return path


def export_chart_png(
    figure: Figure,
    destination: str | Path,
    dpi: int = 150,
) -> Path:
    """Export a Matplotlib figure as a PNG image."""
    if not isinstance(figure, Figure):
        raise TypeError("figure must be a Matplotlib Figure.")

    if isinstance(dpi, bool) or not isinstance(dpi, int) or dpi <= 0:
        raise ValueError("dpi must be a positive integer.")

    path = _prepare_destination(destination)

    if path.suffix.lower() != ".png":
        raise ValueError("Chart export requires a .png destination.")

    figure.savefig(
        path,
        format="png",
        dpi=dpi,
        bbox_inches="tight",
    )

    return path


def export_dataframe_excel(
    dataframe: pd.DataFrame,
    destination: str | Path,
) -> Path:
    """Export a DataFrame to an Excel workbook."""
    if not isinstance(dataframe, pd.DataFrame):
        raise TypeError("dataframe must be a pandas DataFrame.")

    path = _prepare_destination(destination)

    if path.suffix.lower() != ".xlsx":
        raise ValueError(
            "Excel export requires an .xlsx destination."
        )

    with pd.ExcelWriter(path, engine="openpyxl") as writer:
        dataframe.to_excel(
            writer,
            sheet_name="Data",
            index=False,
        )

    return path
