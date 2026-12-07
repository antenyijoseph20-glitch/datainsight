
import json

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pytest

from datainsight.reporting.exporter import (
    export_chart_png,
    export_dataframe_csv,
    export_report,
    export_statistics_json,
)


@pytest.fixture
def sample_dataframe():
    return pd.DataFrame({
        "product": ["Laptop", "Mouse", "Keyboard"],
        "quantity": [2, 5, 3],
        "revenue": [2000.0, 500.0, 750.0],
    })


def test_export_dataframe_csv(sample_dataframe, tmp_path):
    destination = tmp_path / "exports" / "sales.csv"

    result = export_dataframe_csv(
        sample_dataframe,
        destination,
    )

    assert result == destination
    assert destination.exists()

    exported = pd.read_csv(destination)

    pd.testing.assert_frame_equal(
        exported,
        sample_dataframe,
    )


def test_csv_export_rejects_non_dataframe(tmp_path):
    with pytest.raises(TypeError):
        export_dataframe_csv(
            ["invalid"],
            tmp_path / "data.csv",
        )


def test_csv_export_rejects_wrong_extension(
    sample_dataframe,
    tmp_path,
):
    with pytest.raises(ValueError):
        export_dataframe_csv(
            sample_dataframe,
            tmp_path / "data.json",
        )


def test_export_statistics_json(tmp_path):
    destination = tmp_path / "exports" / "statistics.json"

    statistics = {
        "total_orders": 10,
        "net_revenue": 250000.50,
    }

    result = export_statistics_json(
        statistics,
        destination,
    )

    assert result == destination
    assert destination.exists()

    with destination.open(encoding="utf-8") as file:
        exported = json.load(file)

    assert exported == statistics


def test_json_export_supports_numpy_values(tmp_path):
    destination = tmp_path / "statistics.json"

    statistics = {
        "count": np.int64(10),
        "average": np.float64(25.5),
        "valid": np.bool_(True),
        "values": np.array([1, 2, 3]),
    }

    export_statistics_json(statistics, destination)

    with destination.open(encoding="utf-8") as file:
        exported = json.load(file)

    assert exported["count"] == 10
    assert exported["average"] == 25.5
    assert exported["valid"] is True
    assert exported["values"] == [1, 2, 3]


def test_json_export_handles_non_finite_values(tmp_path):
    destination = tmp_path / "statistics.json"

    statistics = {
        "infinity": float("inf"),
        "not_a_number": float("nan"),
        "numpy_infinity": np.float64("inf"),
    }

    export_statistics_json(statistics, destination)

    with destination.open(encoding="utf-8") as file:
        exported = json.load(file)

    assert exported["infinity"] is None
    assert exported["not_a_number"] is None
    assert exported["numpy_infinity"] is None


def test_json_export_rejects_non_dictionary(tmp_path):
    with pytest.raises(TypeError):
        export_statistics_json(
            ["invalid"],
            tmp_path / "statistics.json",
        )


def test_json_export_rejects_wrong_extension(tmp_path):
    with pytest.raises(ValueError):
        export_statistics_json(
            {"total": 10},
            tmp_path / "statistics.csv",
        )


def test_export_markdown_report(tmp_path):
    destination = tmp_path / "reports" / "report.md"
    content = "# Sales Report\n\nTotal revenue: 5000"

    result = export_report(content, destination)

    assert result == destination
    assert destination.read_text(encoding="utf-8") == content


def test_export_html_report(tmp_path):
    destination = tmp_path / "reports" / "report.html"
    content = "<html><body>Report</body></html>"

    result = export_report(content, destination)

    assert result == destination
    assert destination.read_text(encoding="utf-8") == content


def test_report_export_rejects_non_string_content(tmp_path):
    with pytest.raises(TypeError):
        export_report(
            123,
            tmp_path / "report.md",
        )


def test_report_export_rejects_unsupported_extension(tmp_path):
    with pytest.raises(ValueError):
        export_report(
            "Report",
            tmp_path / "report.txt",
        )


def test_export_chart_png(tmp_path):
    figure, axis = plt.subplots()
    axis.plot([1, 2, 3], [10, 20, 30])

    destination = tmp_path / "charts" / "sales.png"

    try:
        result = export_chart_png(
            figure,
            destination,
        )

        assert result == destination
        assert destination.exists()
        assert destination.stat().st_size > 0
    finally:
        plt.close(figure)


def test_chart_export_rejects_non_figure(tmp_path):
    with pytest.raises(TypeError):
        export_chart_png(
            "not a figure",
            tmp_path / "chart.png",
        )


def test_chart_export_rejects_invalid_dpi(tmp_path):
    figure, _ = plt.subplots()

    try:
        with pytest.raises(ValueError):
            export_chart_png(
                figure,
                tmp_path / "chart.png",
                dpi=0,
            )
    finally:
        plt.close(figure)


def test_chart_export_rejects_wrong_extension(tmp_path):
    figure, _ = plt.subplots()

    try:
        with pytest.raises(ValueError):
            export_chart_png(
                figure,
                tmp_path / "chart.jpg",
            )
    finally:
        plt.close(figure)


def test_export_functions_reject_invalid_destination(
    sample_dataframe,
):
    with pytest.raises(TypeError):
        export_dataframe_csv(
            sample_dataframe,
            123,
        )


def test_export_dataframe_excel(tmp_path):
    from datainsight.reporting.exporter import (
        export_dataframe_excel,
    )

    dataframe = pd.DataFrame({
        "product": ["Laptop", "Chair"],
        "quantity": [2, 3],
    })

    destination = tmp_path / "sales.xlsx"

    result = export_dataframe_excel(
        dataframe,
        destination,
    )

    assert result == destination
    assert destination.exists()

    exported = pd.read_excel(destination)

    pd.testing.assert_frame_equal(
        exported,
        dataframe,
    )


def test_export_dataframe_excel_rejects_invalid_dataframe(
    tmp_path,
):
    from datainsight.reporting.exporter import (
        export_dataframe_excel,
    )

    with pytest.raises(TypeError):
        export_dataframe_excel(
            ["Laptop", "Chair"],
            tmp_path / "sales.xlsx",
        )


def test_export_dataframe_excel_rejects_wrong_extension(
    tmp_path,
):
    from datainsight.reporting.exporter import (
        export_dataframe_excel,
    )

    dataframe = pd.DataFrame({
        "product": ["Laptop"],
    })

    with pytest.raises(ValueError):
        export_dataframe_excel(
            dataframe,
            tmp_path / "sales.csv",
        )
