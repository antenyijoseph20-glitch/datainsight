
from __future__ import annotations

import html
from datetime import datetime, timezone

import markdown
import pandas as pd

from datainsight.analysis.insights import BusinessInsight
from datainsight.data.cleaner import CleaningResult
from datainsight.data.profiler import DataProfile
from datainsight.data.validator import ValidationReport


def _format_bytes(size: int) -> str:
    """Format memory usage in a readable unit."""
    if size < 1024:
        return f"{size} B"

    if size < 1024**2:
        return f"{size / 1024:.2f} KB"

    if size < 1024**3:
        return f"{size / (1024**2):.2f} MB"

    return f"{size / (1024**3):.2f} GB"


def _format_number(value: object) -> str:
    """Format numeric values while preserving non-numeric values."""
    if isinstance(value, bool):
        return str(value)

    if isinstance(value, int):
        return f"{value:,}"

    if isinstance(value, float):
        return f"{value:,.2f}"

    return str(value)


def _format_table_cell(value: object) -> str:
    """Make values safe for use inside Markdown table cells."""
    text = str(value)

    return (
        text.replace("\\", "\\\\")
        .replace("|", "\\|")
        .replace("\r\n", " ")
        .replace("\n", " ")
        .replace("\r", " ")
    )


def _validate_report_metadata(
    dataset_name: str,
    dataset_type: str,
) -> None:
    """Validate common report metadata."""
    if not isinstance(dataset_name, str) or not dataset_name.strip():
        raise ValueError("dataset_name must be a non-empty string.")

    if not isinstance(dataset_type, str) or not dataset_type.strip():
        raise ValueError("dataset_type must be a non-empty string.")


def _metadata_lines(
    dataset_name: str,
    dataset_type: str,
) -> list[str]:
    """Create consistent report identification metadata."""
    generated_at = datetime.now(timezone.utc).strftime(
        "%Y-%m-%d %H:%M UTC"
    )

    return [
        f"**Dataset:** {_format_table_cell(dataset_name.strip())}",
        f"**Dataset version:** {_format_table_cell(dataset_type.strip())}",
        f"**Generated:** {generated_at}",
        "",
    ]


def generate_data_quality_report(
    profile: DataProfile,
    validation: ValidationReport,
    cleaning_result: CleaningResult | None = None,
    title: str = "Data Quality Report",
    dataset_name: str = "Unnamed dataset",
    dataset_type: str = "Original",
) -> str:
    """
    Generate a Markdown report describing dataset quality,
    validation results, and optional cleaning actions.
    """
    if not isinstance(profile, DataProfile):
        raise TypeError("profile must be a DataProfile instance.")

    if not isinstance(validation, ValidationReport):
        raise TypeError("validation must be a ValidationReport instance.")

    if cleaning_result is not None and not isinstance(
        cleaning_result, CleaningResult
    ):
        raise TypeError("cleaning_result must be a CleaningResult instance.")

    if not isinstance(title, str) or not title.strip():
        raise ValueError("title must be a non-empty string.")

    _validate_report_metadata(dataset_name, dataset_type)

    overview = profile.overview

    lines = [
        f"# {title.strip()}",
        "",
        *_metadata_lines(dataset_name, dataset_type),
        "## 1. Dataset Overview",
        "",
        "| Metric | Value |",
        "|---|---:|",
        f"| Total rows | {overview.total_rows:,} |",
        f"| Total columns | {overview.total_columns:,} |",
        f"| Duplicate rows | {overview.duplicate_rows:,} |",
        f"| Memory usage | {_format_bytes(overview.memory_usage_bytes)} |",
        "",
        "## 2. Column Quality",
        "",
        "| Column | Data type | Non-null | Missing | Missing % | Unique |",
        "|---|---|---:|---:|---:|---:|",
    ]

    for column in profile.columns:
        lines.append(
            f"| {_format_table_cell(column.column_name)} "
            f"| {_format_table_cell(column.data_type)} "
            f"| {column.non_null_count:,} "
            f"| {column.missing_count:,} "
            f"| {column.missing_percentage:.2f}% "
            f"| {column.unique_values:,} |"
        )

    lines.extend([
        "",
        "## 3. Numerical Summaries",
        "",
    ])

    if profile.numerical_summaries:
        lines.extend([
            "| Column | Count | Mean | Median | Std. Dev. | Min | Max |",
            "|---|---:|---:|---:|---:|---:|---:|",
        ])

        for summary in profile.numerical_summaries:
            lines.append(
                f"| {_format_table_cell(summary.column_name)} "
                f"| {summary.count:,} "
                f"| {_format_number(summary.mean)} "
                f"| {_format_number(summary.median)} "
                f"| {_format_number(summary.standard_deviation)} "
                f"| {_format_number(summary.minimum)} "
                f"| {_format_number(summary.maximum)} |"
            )
    else:
        lines.append("No numerical columns were available for summary.")

    lines.extend([
        "",
        "## 4. Categorical Summaries",
        "",
    ])

    if profile.categorical_summaries:
        lines.extend([
            "| Column | Unique values | Most frequent value | Frequency |",
            "|---|---:|---|---:|",
        ])

        for summary in profile.categorical_summaries:
            frequent_value = (
                summary.most_frequent_value
                if summary.most_frequent_value is not None
                else "N/A"
            )

            lines.append(
                f"| {_format_table_cell(summary.column_name)} "
                f"| {summary.unique_values:,} "
                f"| {_format_table_cell(frequent_value)} "
                f"| {summary.most_frequent_count:,} |"
            )
    else:
        lines.append("No categorical columns were available for summary.")

    lines.extend([
        "",
        "## 5. Validation Results",
        "",
        (
            f"**Validation status:** "
            f"{'Valid' if validation.is_valid else 'Invalid'}"
        ),
        "",
        f"**Errors:** {len(validation.errors)}",
        "",
    ])

    if validation.errors:
        for error in validation.errors:
            lines.append(f"- {error}")
    else:
        lines.append("No validation errors were reported.")

    lines.extend([
        "",
        f"**Warnings:** {len(validation.warnings)}",
        "",
    ])

    if validation.warnings:
        for warning in validation.warnings:
            lines.append(f"- {warning}")
    else:
        lines.append("No validation warnings were reported.")

    lines.extend([
        "",
        "## 6. Cleaning Summary",
        "",
    ])

    if cleaning_result is None:
        lines.append("No cleaning result was supplied for this report.")
    elif not cleaning_result.actions:
        lines.append("No cleaning actions were recorded.")
    else:
        lines.extend([
            "| Action | Column | Rows affected | Details |",
            "|---|---|---:|---|",
        ])

        for action in cleaning_result.actions:
            column_name = action.column_name or "All columns"

            lines.append(
                f"| {_format_table_cell(action.action)} "
                f"| {_format_table_cell(column_name)} "
                f"| {action.rows_affected:,} "
                f"| {_format_table_cell(action.details)} |"
            )

    if cleaning_result is not None:
        lines.extend([
            "",
            "### Outlier Detection",
            "",
        ])

        if cleaning_result.outlier_flags:
            for column, row_positions in cleaning_result.outlier_flags.items():
                lines.append(
                    f"- **{_format_table_cell(column)}:** "
                    f"{len(row_positions)} potential outlier(s) flagged."
                )
        else:
            lines.append("No outlier flags were recorded.")

    lines.extend([
        "",
        "---",
        "",
        (
            "*Generated by DataInsight. Findings describe the supplied "
            "dataset and do not establish causal relationships. "
            "Validation results reflect the checks performed by "
            "DataInsight and should not be interpreted as a guarantee "
            "that the dataset is error-free.*"
        ),
    ])

    return "\n".join(lines)


def generate_business_report(
    sales_metrics: dict,
    insights: list[BusinessInsight],
    grouped_analysis: dict[str, pd.DataFrame] | None = None,
    title: str = "Business Analysis Report",
    dataset_name: str = "Unnamed dataset",
    dataset_type: str = "Original",
) -> str:
    """
    Generate a Markdown business report from sales metrics,
    business insights, and optional grouped analysis.
    """
    if not isinstance(sales_metrics, dict):
        raise TypeError("sales_metrics must be a dictionary.")

    if not isinstance(insights, list) or not all(
        isinstance(item, BusinessInsight) for item in insights
    ):
        raise TypeError(
            "insights must be a list of BusinessInsight instances."
        )

    if grouped_analysis is not None:
        if not isinstance(grouped_analysis, dict):
            raise TypeError("grouped_analysis must be a dictionary.")

        if not all(
            isinstance(dataframe, pd.DataFrame)
            for dataframe in grouped_analysis.values()
        ):
            raise TypeError(
                "Every grouped analysis value must be a DataFrame."
            )

    if not isinstance(title, str) or not title.strip():
        raise ValueError("title must be a non-empty string.")

    _validate_report_metadata(dataset_name, dataset_type)

    lines = [
        f"# {title.strip()}",
        "",
        *_metadata_lines(dataset_name, dataset_type),
        "## 1. Sales Performance",
        "",
        "| Metric | Value |",
        "|---|---:|",
    ]

    if sales_metrics:
        for metric, value in sales_metrics.items():
            readable_name = str(metric).replace("_", " ").title()

            lines.append(
                f"| {_format_table_cell(readable_name)} "
                f"| {_format_table_cell(_format_number(value))} |"
            )
    else:
        lines.append("| No sales metrics supplied | N/A |")

    lines.extend([
        "",
        "## 2. Business Insights",
        "",
    ])

    if insights:
        for index, insight in enumerate(insights, start=1):
            lines.extend([
                f"### {index}. {insight.title}",
                "",
                f"**Category:** {insight.category}",
                "",
                f"**Importance:** {insight.importance}",
                "",
                insight.description,
                "",
                (
                    f"**{insight.metric_name}:** "
                    f"{_format_number(insight.metric_value)}"
                ),
                "",
            ])
    else:
        lines.append("No business insights were supplied.")

    if grouped_analysis is not None:
        lines.extend([
            "## 3. Grouped Analysis",
            "",
        ])

        if grouped_analysis:
            for group_name, dataframe in grouped_analysis.items():
                lines.extend([
                    f"### Analysis by {_format_table_cell(group_name)}",
                    "",
                ])

                if dataframe.empty:
                    lines.append("No grouped results available.")
                else:
                    lines.append(
                        dataframe.to_markdown(index=False)
                    )

                lines.append("")
        else:
            lines.append("No grouped analysis was supplied.")

    lines.extend([
        "---",
        "",
        (
            "*Generated by DataInsight. Business insights are descriptive "
            "and should not be interpreted as proof of causation. "
            "Review the underlying dataset and business context before "
            "making operational or financial decisions.*"
        ),
    ])

    return "\n".join(lines)


def generate_html_report(
    markdown_content: str,
    title: str = "DataInsight Report",
) -> str:
    """Convert Markdown content into a responsive standalone HTML report."""
    if not isinstance(markdown_content, str):
        raise TypeError("markdown_content must be a string.")

    if not isinstance(title, str) or not title.strip():
        raise ValueError("title must be a non-empty string.")

    # Escape raw HTML before Markdown conversion.
    safe_content = html.escape(markdown_content)

    rendered_content = markdown.markdown(
        safe_content,
        extensions=["tables", "fenced_code"],
    )

    safe_title = html.escape(title.strip())

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <meta name="generator" content="DataInsight">
    <title>{safe_title}</title>
    <style>
        :root {{
            color-scheme: light;
            font-family: Inter, -apple-system, BlinkMacSystemFont,
                "Segoe UI", Arial, sans-serif;
            color: #1e293b;
            background: #f1f5f9;
        }}

        * {{
            box-sizing: border-box;
        }}

        body {{
            margin: 0;
            padding: 40px 20px;
            line-height: 1.65;
        }}

        main {{
            max-width: 1050px;
            margin: 0 auto;
            padding: 44px;
            background: #ffffff;
            border: 1px solid #e2e8f0;
            border-radius: 12px;
            box-shadow: 0 8px 28px rgba(15, 23, 42, 0.06);
        }}

        h1, h2, h3 {{
            color: #0f172a;
            line-height: 1.3;
        }}

        h1 {{
            margin-top: 0;
            padding-bottom: 18px;
            border-bottom: 2px solid #e2e8f0;
            font-size: 2rem;
        }}

        h2 {{
            margin-top: 36px;
            padding-bottom: 10px;
            border-bottom: 1px solid #e2e8f0;
            font-size: 1.35rem;
        }}

        h3 {{
            margin-top: 26px;
            font-size: 1.05rem;
        }}

        p, li {{
            color: #334155;
        }}

        table {{
            width: 100%;
            margin: 20px 0 28px;
            border-collapse: collapse;
            font-size: 0.92rem;
        }}

        th, td {{
            padding: 11px 13px;
            border: 1px solid #e2e8f0;
            text-align: left;
            vertical-align: top;
            overflow-wrap: anywhere;
        }}

        th {{
            background: #f1f5f9;
            color: #0f172a;
            font-weight: 600;
        }}

        tr:nth-child(even) td {{
            background: #f8fafc;
        }}

        code {{
            padding: 2px 5px;
            border-radius: 4px;
            background: #f1f5f9;
            font-family: Consolas, monospace;
        }}

        pre {{
            overflow-x: auto;
            padding: 16px;
            border-radius: 8px;
            background: #f1f5f9;
        }}

        pre code {{
            padding: 0;
            background: transparent;
        }}

        blockquote {{
            margin-left: 0;
            padding: 10px 18px;
            border-left: 4px solid #94a3b8;
            background: #f8fafc;
        }}

        hr {{
            margin: 32px 0;
            border: 0;
            border-top: 1px solid #e2e8f0;
        }}

        @media (max-width: 700px) {{
            body {{
                padding: 12px;
            }}

            main {{
                padding: 22px 16px;
                border-radius: 8px;
            }}

            h1 {{
                font-size: 1.6rem;
            }}

            table {{
                display: block;
                overflow-x: auto;
                white-space: nowrap;
            }}
        }}

        @media print {{
            :root {{
                background: #ffffff;
            }}

            body {{
                padding: 0;
                background: #ffffff;
            }}

            main {{
                max-width: none;
                padding: 0;
                border: 0;
                box-shadow: none;
            }}

            h2, h3 {{
                break-after: avoid;
            }}

            tr {{
                break-inside: avoid;
            }}
        }}
    </style>
</head>
<body>
    <main>
        {rendered_content}
    </main>
</body>
</html>
"""
