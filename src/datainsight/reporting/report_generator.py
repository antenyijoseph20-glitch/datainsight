
from __future__ import annotations

import html
from datetime import datetime, timezone

import pandas as pd
import markdown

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

    if isinstance(value, (int, float)):
        return f"{value:,.2f}" if isinstance(value, float) else f"{value:,}"

    return str(value)


def generate_data_quality_report(
    profile: DataProfile,
    validation: ValidationReport,
    cleaning_result: CleaningResult | None = None,
    title: str = "Data Quality Report",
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

    overview = profile.overview

    lines = [
        f"# {title.strip()}",
        "",
        f"**Generated:** {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}",
        "",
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
            f"| {column.column_name} "
            f"| {column.data_type} "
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
                f"| {summary.column_name} "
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
                f"| {summary.column_name} "
                f"| {summary.unique_values:,} "
                f"| {frequent_value} "
                f"| {summary.most_frequent_count:,} |"
            )
    else:
        lines.append("No categorical columns were available for summary.")

    lines.extend([
        "",
        "## 5. Validation Results",
        "",
        f"**Validation status:** {'Valid' if validation.is_valid else 'Invalid'}",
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
                f"| {action.action} "
                f"| {column_name} "
                f"| {action.rows_affected:,} "
                f"| {action.details} |"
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
                    f"- **{column}:** {len(row_positions)} potential outlier(s) flagged."
                )
        else:
            lines.append("No outlier flags were recorded.")

    lines.extend([
        "",
        "---",
        "",
        "*Generated by DataInsight. Findings describe the supplied dataset "
        "and do not establish causal relationships.*",
    ])

    return "\n".join(lines)


def generate_business_report(
    sales_metrics: dict,
    insights: list[BusinessInsight],
    grouped_analysis: dict[str, pd.DataFrame] | None = None,
    title: str = "Business Analysis Report",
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
        raise TypeError("insights must be a list of BusinessInsight instances.")

    if grouped_analysis is not None:
        if not isinstance(grouped_analysis, dict):
            raise TypeError("grouped_analysis must be a dictionary.")

        if not all(
            isinstance(dataframe, pd.DataFrame)
            for dataframe in grouped_analysis.values()
        ):
            raise TypeError("Every grouped analysis value must be a DataFrame.")

    if not isinstance(title, str) or not title.strip():
        raise ValueError("title must be a non-empty string.")

    lines = [
        f"# {title.strip()}",
        "",
        f"**Generated:** {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}",
        "",
        "## 1. Sales Performance",
        "",
        "| Metric | Value |",
        "|---|---:|",
    ]

    if sales_metrics:
        for metric, value in sales_metrics.items():
            readable_name = metric.replace("_", " ").title()
            lines.append(
                f"| {readable_name} | {_format_number(value)} |"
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
                f"**{insight.metric_name}:** {_format_number(insight.metric_value)}",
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
                    f"### Analysis by {group_name}",
                    "",
                ])

                if dataframe.empty:
                    lines.append("No grouped results available.")
                else:
                    lines.append(dataframe.to_markdown(index=False))

                lines.append("")
        else:
            lines.append("No grouped analysis was supplied.")

    lines.extend([
        "---",
        "",
        "*Generated by DataInsight. Business insights are descriptive "
        "and should not be interpreted as proof of causation.*",
    ])

    return "\n".join(lines)



def generate_html_report(
    markdown_content: str,
    title: str = "DataInsight Report",
) -> str:
    """Convert Markdown content into a standalone HTML document."""
    if not isinstance(markdown_content, str):
        raise TypeError("markdown_content must be a string.")

    if not isinstance(title, str) or not title.strip():
        raise ValueError("title must be a non-empty string.")

    # Escape raw HTML before Markdown conversion to prevent HTML injection.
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
    <title>{safe_title}</title>
    <style>
        body {{
            max-width: 1000px;
            margin: 40px auto;
            padding: 0 24px;
            font-family: Arial, sans-serif;
            line-height: 1.6;
            color: #263238;
            background: #f8fafc;
        }}
        main {{
            background: white;
            padding: 32px;
            border-radius: 10px;
        }}
        table {{
            width: 100%;
            border-collapse: collapse;
            margin: 20px 0;
        }}
        th, td {{
            border: 1px solid #ddd;
            padding: 10px;
            text-align: left;
        }}
        th {{
            background: #eef2f7;
        }}
        pre {{
            overflow-x: auto;
            padding: 12px;
            background: #f1f5f9;
        }}
        @media (max-width: 600px) {{
            body {{ margin: 16px auto; padding: 0 12px; }}
            main {{ padding: 18px; }}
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
