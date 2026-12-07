
import pandas as pd
import pytest

from datainsight.analysis.insights import BusinessInsight
from datainsight.data.cleaner import CleaningAction, CleaningResult
from datainsight.data.profiler import (
    CategoricalSummary,
    ColumnProfile,
    DataProfile,
    DatasetOverview,
    NumericalSummary,
)
from datainsight.data.validator import ValidationReport
from datainsight.reporting.report_generator import (
    generate_business_report,
    generate_data_quality_report,
    generate_html_report,
)


@pytest.fixture
def sample_profile():
    return DataProfile(
        overview=DatasetOverview(
            total_rows=10,
            total_columns=2,
            duplicate_rows=1,
            memory_usage_bytes=2048,
        ),
        columns=[
            ColumnProfile(
                column_name="quantity",
                data_type="int64",
                non_null_count=10,
                missing_count=0,
                missing_percentage=0.0,
                unique_values=5,
            ),
            ColumnProfile(
                column_name="region",
                data_type="object",
                non_null_count=8,
                missing_count=2,
                missing_percentage=20.0,
                unique_values=3,
            ),
        ],
        numerical_summaries=[
            NumericalSummary(
                column_name="quantity",
                count=10,
                mean=5.5,
                median=5.0,
                standard_deviation=2.5,
                minimum=1.0,
                maximum=10.0,
                first_quartile=3.0,
                third_quartile=8.0,
            )
        ],
        categorical_summaries=[
            CategoricalSummary(
                column_name="region",
                unique_values=3,
                most_frequent_value="North",
                most_frequent_count=5,
            )
        ],
    )


@pytest.fixture
def sample_validation():
    return ValidationReport(
        errors=[],
        warnings=["2 missing values found."],
    )


@pytest.fixture
def sample_cleaning_result():
    return CleaningResult(
        dataframe=pd.DataFrame({"quantity": [1, 2, 3]}),
        actions=[
            CleaningAction(
                action="trim_whitespace",
                column_name="region",
                rows_affected=2,
                details="Removed surrounding whitespace.",
            )
        ],
        outlier_flags={"quantity": [2]},
    )


@pytest.fixture
def sample_insights():
    return [
        BusinessInsight(
            category="Product Performance",
            title="Top Performing Product",
            description="Laptop generated the highest revenue.",
            metric_name="Net Revenue",
            metric_value=250000,
            importance="high",
        )
    ]


def test_generate_data_quality_report(
    sample_profile,
    sample_validation,
):
    report = generate_data_quality_report(
        sample_profile,
        sample_validation,
    )

    assert isinstance(report, str)
    assert "# Data Quality Report" in report
    assert "Dataset Overview" in report
    assert "Validation Results" in report
    assert "10" in report
    assert "quantity" in report


def test_quality_report_includes_validation_warnings(
    sample_profile,
    sample_validation,
):
    report = generate_data_quality_report(
        sample_profile,
        sample_validation,
    )

    assert "2 missing values found." in report


def test_quality_report_includes_validation_errors(
    sample_profile,
):
    validation = ValidationReport(
        errors=["Duplicate column names detected."],
        warnings=[],
    )

    report = generate_data_quality_report(
        sample_profile,
        validation,
    )

    assert "Invalid" in report
    assert "Duplicate column names detected." in report


def test_quality_report_includes_cleaning_actions(
    sample_profile,
    sample_validation,
    sample_cleaning_result,
):
    report = generate_data_quality_report(
        sample_profile,
        sample_validation,
        sample_cleaning_result,
    )

    assert "Cleaning Summary" in report
    assert "trim_whitespace" in report
    assert "Removed surrounding whitespace." in report


def test_quality_report_includes_outlier_flags(
    sample_profile,
    sample_validation,
    sample_cleaning_result,
):
    report = generate_data_quality_report(
        sample_profile,
        sample_validation,
        sample_cleaning_result,
    )

    assert "Outlier Detection" in report
    assert "1 potential outlier" in report


def test_quality_report_handles_no_cleaning_result(
    sample_profile,
    sample_validation,
):
    report = generate_data_quality_report(
        sample_profile,
        sample_validation,
    )

    assert "No cleaning result was supplied" in report


def test_quality_report_rejects_invalid_profile(sample_validation):
    with pytest.raises(TypeError):
        generate_data_quality_report(
            {"rows": 10},
            sample_validation,
        )


def test_quality_report_rejects_invalid_validation(sample_profile):
    with pytest.raises(TypeError):
        generate_data_quality_report(
            sample_profile,
            [],
        )


def test_quality_report_rejects_empty_title(
    sample_profile,
    sample_validation,
):
    with pytest.raises(ValueError):
        generate_data_quality_report(
            sample_profile,
            sample_validation,
            title=" ",
        )


def test_generate_business_report(sample_insights):
    report = generate_business_report(
        sales_metrics={
            "total_orders": 10,
            "net_revenue": 250000.0,
        },
        insights=sample_insights,
    )

    assert isinstance(report, str)
    assert "# Business Analysis Report" in report
    assert "Sales Performance" in report
    assert "250,000.00" in report
    assert "Top Performing Product" in report


def test_business_report_includes_grouped_analysis(sample_insights):
    grouped = pd.DataFrame({
        "region": ["North", "South"],
        "net_revenue": [150000, 100000],
    })

    report = generate_business_report(
        sales_metrics={"net_revenue": 250000},
        insights=sample_insights,
        grouped_analysis={"region": grouped},
    )

    assert "Grouped Analysis" in report
    assert "Analysis by region" in report
    assert "North" in report


def test_business_report_handles_empty_insights():
    report = generate_business_report(
        sales_metrics={},
        insights=[],
    )

    assert "No business insights were supplied." in report
    assert "No sales metrics supplied" in report


def test_business_report_rejects_invalid_metrics():
    with pytest.raises(TypeError):
        generate_business_report(
            sales_metrics=[],
            insights=[],
        )


def test_business_report_rejects_invalid_insights():
    with pytest.raises(TypeError):
        generate_business_report(
            sales_metrics={},
            insights=["not an insight"],
        )


def test_business_report_rejects_invalid_grouped_analysis():
    with pytest.raises(TypeError):
        generate_business_report(
            sales_metrics={},
            insights=[],
            grouped_analysis={"region": ["North", "South"]},
        )


def test_business_report_rejects_empty_title():
    with pytest.raises(ValueError):
        generate_business_report(
            sales_metrics={},
            insights=[],
            title=" ",
        )


def test_generate_html_report():
    html_report = generate_html_report(
        "# Sales Report\n\nRevenue: 1000",
        title="Sales Report",
    )

    assert "<!DOCTYPE html>" in html_report
    assert "<title>Sales Report</title>" in html_report
    assert "Sales Report" in html_report
    assert "Revenue: 1000" in html_report


def test_html_report_escapes_html_content():
    html_report = generate_html_report(
        "<script>alert('test')</script>"
    )

    assert "<script>" not in html_report
    assert "&lt;script&gt;" in html_report


def test_html_report_rejects_non_string_content():
    with pytest.raises(TypeError):
        generate_html_report(123)


def test_html_report_rejects_empty_title():
    with pytest.raises(ValueError):
        generate_html_report(
            "# Report",
            title=" ",
        )


def test_html_report_renders_markdown_heading():
    result = generate_html_report("# Sales Report")

    assert "<h1>Sales Report</h1>" in result


def test_html_report_renders_markdown_tables():
    content = "| Product | Sales |\n|---|---:|\n| Laptop | 1000 |"

    result = generate_html_report(content)

    assert "<table>" in result
    assert "<th>Product</th>" in result
    assert "<td>Laptop</td>" in result


def test_quality_report_includes_dataset_metadata(
    sample_profile,
    sample_validation,
):
    report = generate_data_quality_report(
        sample_profile,
        sample_validation,
        dataset_name="customer_sales.csv",
        dataset_type="Cleaned",
    )

    assert "customer_sales.csv" in report
    assert "Cleaned" in report
    assert "Generated:" in report


def test_quality_report_rejects_empty_dataset_metadata(
    sample_profile,
    sample_validation,
):
    with pytest.raises(ValueError):
        generate_data_quality_report(
            sample_profile,
            sample_validation,
            dataset_name=" ",
        )


def test_quality_report_escapes_markdown_table_cells(
    sample_profile,
    sample_validation,
):
    from dataclasses import replace

    sample_profile.columns[0] = replace(
        sample_profile.columns[0],
        column_name="sales|quantity\ncontinued",
    )

    report = generate_data_quality_report(
        sample_profile,
        sample_validation,
    )

    assert "sales\\|quantity continued" in report


def test_business_report_includes_dataset_metadata(sample_insights):
    report = generate_business_report(
        sales_metrics={"net_revenue": 250000},
        insights=sample_insights,
        dataset_name="customer_sales.csv",
        dataset_type="Original",
    )

    assert "customer_sales.csv" in report
    assert "Original" in report
    assert "Generated:" in report


def test_business_report_rejects_empty_dataset_metadata(
    sample_insights,
):
    with pytest.raises(ValueError):
        generate_business_report(
            sales_metrics={},
            insights=sample_insights,
            dataset_name=" ",
        )