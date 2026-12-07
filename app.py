
from __future__ import annotations

from pathlib import Path
import re
import tempfile

import pandas as pd
import streamlit as st

from datainsight.data.loader import load_dataset
from datainsight.data.validator import validate_dataset
from datainsight.data.profiler import profile_dataset
from datainsight.data.cleaner import CleaningConfig, clean_dataset
from datainsight.analysis.statistics import (
    calculate_numeric_statistics,
    calculate_categorical_statistics,
    calculate_sales_metrics,
)

from datainsight.analysis.insights import generate_business_insights
from datainsight.reporting import (
    export_dataframe_csv,
    export_dataframe_excel,
    export_statistics_json,
    generate_business_report,
    generate_data_quality_report,
    generate_html_report,
)
from datainsight.visualization.charts import (
    create_histogram,
    create_bar_chart,
    create_box_plot,
    create_scatter_plot,
    create_correlation_heatmap,
)


# ---------------------------------------------------------
# PAGE CONFIGURATION
# ---------------------------------------------------------

st.set_page_config(
    page_title="DataInsight | Data Analysis",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)


# ---------------------------------------------------------
# SESSION STATE
# ---------------------------------------------------------

if "active_dataset" not in st.session_state:
    st.session_state.active_dataset = None

if "active_dataset_name" not in st.session_state:
    st.session_state.active_dataset_name = None

if "cleaning_result" not in st.session_state:
    st.session_state.cleaning_result = None


def clear_active_dataset():
    """Clear the active dataset and its cleaning result."""

    st.session_state.active_dataset = None
    st.session_state.active_dataset_name = None
    st.session_state.cleaning_result = None


def load_and_store_dataset(source, dataset_name):
    """Load and store a new dataset."""

    dataframe = load_dataset(source)

    st.session_state.active_dataset = dataframe
    st.session_state.active_dataset_name = dataset_name
    st.session_state.cleaning_result = None


def normalize_column_name(column_name):
    """Match the column naming convention used by the cleaner."""

    normalized = str(column_name).strip().lower()
    normalized = re.sub(r"[^a-z0-9]+", "_", normalized)

    return normalized.strip("_")


# ---------------------------------------------------------
# APPLICATION HEADER
# ---------------------------------------------------------

st.title("📊 DataInsight")
st.caption("Data Analysis and Reporting System")

st.markdown(
    """
    Upload, inspect, validate and understand your datasets
    through one integrated data analysis workspace.
    """
)

st.divider()


# ---------------------------------------------------------
# SIDEBAR - DATASET INPUT
# ---------------------------------------------------------

st.sidebar.title("DataInsight")
st.sidebar.caption("Dataset Workspace")

st.sidebar.subheader("Upload Dataset")

uploaded_file = st.sidebar.file_uploader(
    "Choose a CSV or Excel file",
    type=["csv", "xlsx"],
    help="Supported formats: CSV and Excel (.xlsx).",
    key="dataset_uploader",
)

use_sample = st.sidebar.checkbox(
    "Use sample customer sales dataset",
    key="sample_dataset_checkbox",
)

st.sidebar.divider()

st.sidebar.caption(
    "DataInsight v0.1.0 | Built with Python and Streamlit"
)


# ---------------------------------------------------------
# DATASET SELECTION AND LOADING
# ---------------------------------------------------------

if uploaded_file is not None:

    try:
        if (
            st.session_state.active_dataset_name != uploaded_file.name
            or st.session_state.active_dataset is None
        ):
            load_and_store_dataset(
                uploaded_file,
                uploaded_file.name,
            )

        st.sidebar.success("Dataset uploaded successfully.")

    except Exception as exc:
        clear_active_dataset()
        st.error(f"Unable to load uploaded dataset: {exc}")

elif use_sample:

    sample_path = Path("data/sample/customer_sales.csv")

    try:
        if (
            st.session_state.active_dataset_name != "customer_sales.csv"
            or st.session_state.active_dataset is None
        ):
            load_and_store_dataset(
                sample_path,
                "customer_sales.csv",
            )

        st.sidebar.success("Sample dataset loaded.")

    except Exception as exc:
        clear_active_dataset()
        st.error(f"Unable to load sample dataset: {exc}")

else:
    clear_active_dataset()


dataframe = st.session_state.active_dataset
dataset_name = st.session_state.active_dataset_name


# ---------------------------------------------------------
# MAIN WORKSPACE
# ---------------------------------------------------------

if dataframe is None:

    st.info(
        "Upload a CSV or Excel dataset, or select the sample "
        "dataset from the sidebar to begin."
    )

    st.subheader("What you can do with DataInsight")

    col1, col2, col3 = st.columns(3)

    with col1:
        st.markdown("### 📁 Dataset Management")
        st.write(
            "Load datasets and inspect their structure "
            "before analysis."
        )

    with col2:
        st.markdown("### 🔍 Data Quality")
        st.write(
            "Identify missing values, duplicate records "
            "and structural issues."
        )

    with col3:
        st.markdown("### 📈 Data Analysis")
        st.write(
            "Explore statistical summaries, visualizations "
            "and business insights."
        )

else:

    # -----------------------------------------------------
    # VALIDATION AND PROFILING
    # -----------------------------------------------------

    validation = validate_dataset(dataframe)

    profile = None

    if validation.is_valid:
        profile = profile_dataset(dataframe)

    st.subheader("Dataset Overview")
    st.write(f"**Dataset:** {dataset_name}")

    if profile is not None:

        metric1, metric2, metric3, metric4 = st.columns(4)

        with metric1:
            st.metric(
                "Total Records",
                f"{profile.overview.total_rows:,}",
            )

        with metric2:
            st.metric(
                "Total Columns",
                f"{profile.overview.total_columns:,}",
            )

        with metric3:
            st.metric(
                "Duplicate Rows",
                f"{profile.overview.duplicate_rows:,}",
            )

        with metric4:
            st.metric(
                "Memory Usage",
                f"{profile.overview.memory_usage_bytes / 1024:.2f} KB",
            )

    st.divider()


    # -----------------------------------------------------
    # DATA QUALITY VALIDATION
    # -----------------------------------------------------

    st.subheader("Data Quality Validation")

    if validation.is_valid:
        st.success("The dataset passed structural validation.")
    else:
        st.error("Structural validation identified problems.")

        for error in validation.errors:
            st.write(f"- {error}")

    # Detailed missing-value analysis
    missing_by_column = dataframe.isna().sum()
    missing_by_column = missing_by_column[missing_by_column > 0]

    if not missing_by_column.empty:
        st.warning("Missing values detected in the dataset.")

        missing_report = pd.DataFrame({
            "Column": missing_by_column.index,
            "Missing Values": missing_by_column.values,
            "Missing (%)": (
                missing_by_column.values / len(dataframe) * 100
            ).round(2),
        })

        st.dataframe(
            missing_report,
            width="stretch",
            hide_index=True,
        )
    else:
        st.success("No missing values detected.")

    # Duplicate record analysis
    duplicate_count = int(dataframe.duplicated().sum())

    if duplicate_count:
        st.warning(
            f"{duplicate_count} duplicate record(s) detected."
        )
    else:
        st.success("No duplicate records detected.")

    # Other validator warnings
    empty_columns = [
        column
        for column in dataframe.columns
        if dataframe[column].isna().all()
    ]

    if empty_columns:
        st.warning(
            f"Completely empty columns: {', '.join(map(str, empty_columns))}"
        )


    # -----------------------------------------------------
    # ORIGINAL DATA PREVIEW
    # -----------------------------------------------------

    st.subheader("Original Dataset Preview")

    st.caption(
        "This is the original dataset. "
        "Cleaning operations will not modify this data."
    )

    preview_rows = st.slider(
        "Number of rows to preview",
        min_value=5,
        max_value=50,
        value=10,
        step=5,
        key="preview_rows",
    )

    st.dataframe(
        dataframe.head(preview_rows),
        width="stretch",
    )

    st.divider()

    # -----------------------------------------------------
    # COLUMN PROFILING
    # -----------------------------------------------------

    if profile is not None:

        st.subheader("Column Profiles")

        column_profile_data = [
            {
                "Column": item.column_name,
                "Data Type": item.data_type,
                "Non-Null Values": item.non_null_count,
                "Missing Values": item.missing_count,
                "Missing (%)": item.missing_percentage,
                "Unique Values": item.unique_values,
            }
            for item in profile.columns
        ]

        st.dataframe(
            pd.DataFrame(column_profile_data),
            width="stretch",
            hide_index=True,
        )

        st.divider()

        st.subheader("Numerical Summary")

        if profile.numerical_summaries:

            numerical_data = [
                {
                    "Column": item.column_name,
                    "Count": item.count,
                    "Mean": item.mean,
                    "Median": item.median,
                    "Std. Deviation": item.standard_deviation,
                    "Minimum": item.minimum,
                    "Maximum": item.maximum,
                    "25%": item.first_quartile,
                    "75%": item.third_quartile,
                }
                for item in profile.numerical_summaries
            ]

            st.dataframe(
                pd.DataFrame(numerical_data),
                width="stretch",
                hide_index=True,
            )

        else:
            st.info("No numerical columns were found.")

        st.divider()

        st.subheader("Categorical Summary")

        if profile.categorical_summaries:

            categorical_data = [
                {
                    "Column": item.column_name,
                    "Unique Values": item.unique_values,
                    "Most Frequent Value": item.most_frequent_value,
                    "Frequency": item.most_frequent_count,
                }
                for item in profile.categorical_summaries
            ]

            st.dataframe(
                pd.DataFrame(categorical_data),
                width="stretch",
                hide_index=True,
            )

        else:
            st.info("No categorical columns were found.")

    else:
        st.warning(
            "Profiling and cleaning are unavailable because "
            "the dataset has structural validation errors."
        )

    st.divider()

    # -----------------------------------------------------
    # DATA CLEANING WORKSPACE
    # -----------------------------------------------------

    st.header("🧹 Data Cleaning Workspace")

    st.write(
        """
        Configure cleaning operations below. You control which
        changes are applied. The original dataset remains unchanged.
        """
    )

    if profile is not None:

        normalize_names = st.checkbox(
            "Normalize column names",
            help="Convert column names to lowercase snake_case.",
        )

        trim_whitespace = st.checkbox(
            "Trim leading and trailing whitespace",
            help="Remove unnecessary whitespace from text values.",
        )

        drop_duplicates = st.checkbox(
            "Remove duplicate rows",
            help="Keep the first occurrence of each duplicate row.",
        )

        # Map original column names to the names that will exist
        # after optional normalization.

        column_mapping = {
            column: (
                normalize_column_name(column)
                if normalize_names
                else column
            )
            for column in dataframe.columns
        }

        effective_columns = list(column_mapping.values())

        reverse_mapping = {
            effective: original
            for original, effective in column_mapping.items()
        }

        st.divider()

        st.subheader("Handle Missing Values")

        fill_columns = st.multiselect(
            "Select columns to fill",
            options=effective_columns,
            help="Choose columns whose missing values should be replaced.",
        )

        fill_strategies = {}

        for column in fill_columns:

            original_column = reverse_mapping[column]
            series = dataframe[original_column]

            if pd.api.types.is_numeric_dtype(series):
                strategies = [
                    "Mean",
                    "Median",
                    "Mode",
                    "Custom value",
                ]
            else:
                strategies = [
                    "Mode",
                    "Custom value",
                ]

            strategy = st.selectbox(
                f"Fill strategy for {column}",
                options=strategies,
                key=f"fill_strategy_{column}",
            )

            custom_value = None

            if strategy == "Custom value":
                custom_value = st.text_input(
                    f"Replacement value for {column}",
                    key=f"custom_fill_{column}",
                )

            fill_strategies[column] = {
                "strategy": strategy,
                "custom_value": custom_value,
            }

        st.divider()

        st.subheader("Remove Rows with Missing Values")

        drop_missing_columns = st.multiselect(
            "Remove rows where these columns are missing",
            options=effective_columns,
            help="A row is removed if any selected column has a missing value.",
        )

        st.divider()

        st.subheader("Convert Data Types")

        conversion_columns = st.multiselect(
            "Select columns for conversion",
            options=effective_columns,
        )

        conversion_types = {}

        for column in conversion_columns:

            conversion_types[column] = st.selectbox(
                f"New data type for {column}",
                options=[
                    "numeric",
                    "datetime",
                    "string",
                    "integer",
                    "float",
                ],
                key=f"conversion_type_{column}",
            )

        st.divider()

        st.subheader("Outlier Detection")

        numerical_columns = [
            column_mapping[item.column_name]
            for item in profile.numerical_summaries
        ]

        outlier_columns = st.multiselect(
            "Select numerical columns to inspect",
            options=numerical_columns,
            help=(
                "Outliers will be flagged using the IQR method. "
                "No values will be removed."
            ),
        )

        st.divider()

        # -------------------------------------------------
        # APPLY CLEANING
        # -------------------------------------------------

        if st.button(
            "Apply Cleaning Operations",
            type="primary",
            width="stretch",
        ):

            try:

                fill_values = {}

                for column, settings in fill_strategies.items():

                    original_column = reverse_mapping[column]
                    series = dataframe[original_column]
                    strategy = settings["strategy"]

                    if strategy == "Mean":
                        fill_value = series.mean()

                    elif strategy == "Median":
                        fill_value = series.median()

                    elif strategy == "Mode":

                        modes = series.mode(dropna=True)

                        if modes.empty:
                            raise ValueError(
                                f"Cannot calculate a mode for '{column}'. "
                                "All values may be missing."
                            )

                        fill_value = modes.iloc[0]

                    else:
                        raw_value = settings["custom_value"]

                        if raw_value == "":
                            raise ValueError(
                                f"Enter a replacement value for '{column}'."
                            )

                        if pd.api.types.is_numeric_dtype(series):
                            fill_value = pd.to_numeric(
                                pd.Series([raw_value]),
                                errors="raise",
                            ).iloc[0]
                        else:
                            fill_value = raw_value

                    fill_values[column] = fill_value

                config = CleaningConfig(
                    trim_whitespace=trim_whitespace,
                    normalize_column_names=normalize_names,
                    drop_duplicates=drop_duplicates,
                    fill_missing_values=fill_values,
                    drop_missing_rows=drop_missing_columns,
                    type_conversions=conversion_types,
                    outlier_columns=outlier_columns,
                )

                result = clean_dataset(dataframe, config)

                st.session_state.cleaning_result = result

                st.success("Cleaning operations completed successfully.")

            except Exception as exc:
                st.session_state.cleaning_result = None
                st.error(f"Cleaning could not be completed: {exc}")

        # -------------------------------------------------
        # CLEANING RESULTS
        # -------------------------------------------------

        result = st.session_state.cleaning_result

        if result is not None:

            st.divider()
            st.subheader("Cleaning Results")

            cleaned_dataframe = result.dataframe

            original_rows = len(dataframe)
            cleaned_rows = len(cleaned_dataframe)

            result_col1, result_col2, result_col3 = st.columns(3)

            with result_col1:
                st.metric(
                    "Original Records",
                    f"{original_rows:,}",
                )

            with result_col2:
                st.metric(
                    "Cleaned Records",
                    f"{cleaned_rows:,}",
                    delta=cleaned_rows - original_rows,
                )

            with result_col3:
                st.metric(
                    "Cleaning Actions",
                    f"{len(result.actions):,}",
                )

            st.subheader("Cleaning Action Log")

            if result.actions:

                action_data = [
                    {
                        "Action": action.action,
                        "Column": action.column_name or "All columns",
                        "Rows Affected": action.rows_affected,
                        "Details": action.details,
                    }
                    for action in result.actions
                ]

                st.dataframe(
                    pd.DataFrame(action_data),
                    width="stretch",
                    hide_index=True,
                )

            else:
                st.info(
                    "No changes were necessary or no cleaning "
                    "operations were selected."
                )

            st.divider()

            st.subheader("Original vs Cleaned Dataset")

            original_tab, cleaned_tab = st.tabs(
                ["Original Dataset", "Cleaned Dataset"]
            )

            with original_tab:
                st.caption("Original data — unchanged.")

                st.dataframe(
                    dataframe.head(preview_rows),
                    width="stretch",
                )

            with cleaned_tab:
                st.caption("Result after the selected operations.")

                st.dataframe(
                    cleaned_dataframe.head(preview_rows),
                    width="stretch",
                )

            # ---------------------------------------------
            # OUTLIER DETAILS
            # ---------------------------------------------

            if result.outlier_flags:

                st.divider()
                st.subheader("Detected Outliers")

                for column, positions in result.outlier_flags.items():

                    st.write(
                        f"**{column}:** {len(positions)} possible outlier(s)"
                    )

                    if positions:
                        st.dataframe(
                            cleaned_dataframe.iloc[positions],
                            width="stretch",
                            hide_index=True,
                        )
                    else:
                        st.info(
                            f"No outliers detected in {column}."
                        )

            st.info(
                "The original dataset has not been modified. "
                "The cleaned result is currently available in this session."
            )




# ---------------------------------------------------------
# STATISTICAL ANALYSIS WORKSPACE
# ---------------------------------------------------------

if st.session_state.active_dataset is not None:

    st.divider()
    st.header("📈 Statistical Analysis")

    original_dataframe = st.session_state.active_dataset
    cleaning_result = st.session_state.cleaning_result

    dataset_options = ["Original Dataset"]

    if cleaning_result is not None:
        dataset_options.append("Cleaned Dataset")

    selected_dataset = st.selectbox(
        "Choose dataset for analysis",
        dataset_options,
    )

    if selected_dataset == "Cleaned Dataset":
        analysis_dataframe = cleaning_result.dataframe
    else:
        analysis_dataframe = original_dataframe

    st.caption(
        f"Currently analysing: {selected_dataset} "
        f"({len(analysis_dataframe):,} records, "
        f"{len(analysis_dataframe.columns):,} columns)"
    )

    # Numerical statistics
    st.subheader("Numerical Statistics")

    numeric_statistics = calculate_numeric_statistics(
        analysis_dataframe
    )

    if numeric_statistics.empty:
        st.info(
            "No numerical columns are available for statistical analysis."
        )
    else:
        st.dataframe(
            numeric_statistics.round(2),
            width="stretch",
        )

    # Categorical statistics
    st.subheader("Categorical Distributions")

    categorical_columns = analysis_dataframe.select_dtypes(
        include=["object", "category", "string"]
    ).columns.tolist()

    if not categorical_columns:
        st.info(
            "No categorical columns are available for distribution analysis."
        )
    else:
        selected_columns = st.multiselect(
            "Select categorical columns to analyse",
            options=categorical_columns,
            default=[categorical_columns[0]],
        )

        if selected_columns:
            categorical_statistics = calculate_categorical_statistics(
                analysis_dataframe,
                columns=selected_columns,
            )

            for column, distribution in categorical_statistics.items():

                st.markdown(f"**{column}**")

                st.dataframe(
                    distribution,
                    width="stretch",
                    hide_index=True,
                )

        else:
            st.info(
                "Select at least one categorical column to view its distribution."
            )



# ---------------------------------------------------------
# VISUALIZATION WORKSPACE
# ---------------------------------------------------------

if st.session_state.active_dataset is not None:

    st.divider()
    st.header("📊 Data Visualization")

    original_dataframe = st.session_state.active_dataset
    cleaning_result = st.session_state.cleaning_result

    visualization_options = ["Original Dataset"]

    if cleaning_result is not None:
        visualization_options.append("Cleaned Dataset")

    visualization_dataset = st.selectbox(
        "Choose dataset for visualization",
        visualization_options,
        key="visualization_dataset",
    )

    if visualization_dataset == "Cleaned Dataset":
        chart_dataframe = cleaning_result.dataframe
    else:
        chart_dataframe = original_dataframe

    st.caption(
        f"Visualizing: {visualization_dataset} "
        f"({len(chart_dataframe):,} records, "
        f"{len(chart_dataframe.columns):,} columns)"
    )

    numeric_columns = chart_dataframe.select_dtypes(
        include="number"
    ).columns.tolist()

    categorical_columns = chart_dataframe.select_dtypes(
        include=["object", "category", "string", "bool"]
    ).columns.tolist()

    chart_type = st.selectbox(
        "Select visualization type",
        [
            "Histogram",
            "Bar Chart",
            "Box Plot",
            "Scatter Plot",
            "Correlation Heatmap",
        ],
        key="visualization_chart_type",
    )

    try:

        if chart_type == "Histogram":

            if not numeric_columns:
                st.info("A histogram requires at least one numerical column.")

            else:
                selected_column = st.selectbox(
                    "Numerical column",
                    numeric_columns,
                    key="histogram_column",
                )

                bins = st.slider(
                    "Number of bins",
                    min_value=5,
                    max_value=50,
                    value=20,
                    key="histogram_bins",
                )

                figure = create_histogram(
                    chart_dataframe,
                    selected_column,
                    bins=bins,
                )

                st.pyplot(figure)
                import matplotlib.pyplot as plt
                plt.close(figure)

        elif chart_type == "Bar Chart":

            if not numeric_columns:
                st.info("A bar chart requires at least one numerical column.")

            elif not categorical_columns:
                st.info("A bar chart requires at least one categorical column.")

            else:
                category_column = st.selectbox(
                    "Category column",
                    categorical_columns,
                    key="bar_category",
                )

                value_column = st.selectbox(
                    "Numerical column",
                    numeric_columns,
                    key="bar_value",
                )

                aggregation = st.selectbox(
                    "Aggregation",
                    ["sum", "mean", "count"],
                    key="bar_aggregation",
                )

                top_n_option = st.selectbox(
                    "Number of categories",
                    ["All categories", "Top 5", "Top 10", "Top 20"],
                    key="bar_top_n",
                )

                top_n = (
                    None
                    if top_n_option == "All categories"
                    else int(top_n_option.split()[1])
                )

                figure = create_bar_chart(
                    chart_dataframe,
                    category_column,
                    value_column,
                    aggregation=aggregation,
                    top_n=top_n,
                )

                st.pyplot(figure)
                import matplotlib.pyplot as plt
                plt.close(figure)

        elif chart_type == "Box Plot":

            if not numeric_columns:
                st.info("A box plot requires at least one numerical column.")

            else:
                selected_column = st.selectbox(
                    "Numerical column",
                    numeric_columns,
                    key="box_column",
                )

                category_options = ["No category"] + categorical_columns

                selected_category = st.selectbox(
                    "Group by category (optional)",
                    category_options,
                    key="box_category",
                )

                category_column = (
                    None
                    if selected_category == "No category"
                    else selected_category
                )

                figure = create_box_plot(
                    chart_dataframe,
                    selected_column,
                    category_column=category_column,
                )

                st.pyplot(figure)
                import matplotlib.pyplot as plt
                plt.close(figure)

        elif chart_type == "Scatter Plot":

            if len(numeric_columns) < 2:
                st.info(
                    "A scatter plot requires at least two numerical columns."
                )

            else:
                x_column = st.selectbox(
                    "X-axis",
                    numeric_columns,
                    key="scatter_x",
                )

                y_options = [
                    column for column in numeric_columns
                    if column != x_column
                ]

                y_column = st.selectbox(
                    "Y-axis",
                    y_options,
                    key="scatter_y",
                )

                figure = create_scatter_plot(
                    chart_dataframe,
                    x_column,
                    y_column,
                )

                st.pyplot(figure)
                import matplotlib.pyplot as plt
                plt.close(figure)

        elif chart_type == "Correlation Heatmap":

            if len(numeric_columns) < 2:
                st.info(
                    "A correlation heatmap requires at least two numerical columns."
                )

            else:
                correlation_method = st.selectbox(
                    "Correlation method",
                    ["pearson", "spearman", "kendall"],
                    key="correlation_method",
                )

                figure = create_correlation_heatmap(
                    chart_dataframe,
                    method=correlation_method,
                )

                st.pyplot(figure)
                import matplotlib.pyplot as plt
                plt.close(figure)

    except (ValueError, TypeError) as exc:
        st.warning(f"Unable to generate this visualization: {exc}")


# ---------------------------------------------------------
# BUSINESS INSIGHTS WORKSPACE
# ---------------------------------------------------------

if st.session_state.active_dataset is not None:

    st.divider()
    st.header("💼 Business Insights")

    original_dataframe = st.session_state.active_dataset
    cleaning_result = st.session_state.cleaning_result

    insights_options = ["Original Dataset"]

    if cleaning_result is not None:
        insights_options.append("Cleaned Dataset")

    insights_dataset = st.selectbox(
        "Choose dataset for business analysis",
        insights_options,
        key="business_insights_dataset",
    )

    if insights_dataset == "Cleaned Dataset":
        business_dataframe = cleaning_result.dataframe
    else:
        business_dataframe = original_dataframe

    st.caption(
        f"Analysing: {insights_dataset} "
        f"({len(business_dataframe):,} records, "
        f"{len(business_dataframe.columns):,} columns)"
    )

    if business_dataframe.empty:

        st.info(
            "The selected dataset contains no records to analyse."
        )

    else:

        required_sales_columns = {
            "order_id",
            "quantity",
            "unit_price",
        }

        missing_sales_columns = sorted(
            required_sales_columns - set(business_dataframe.columns)
        )

        if missing_sales_columns:

            st.info(
                "Business Insights currently requires a sales dataset "
                "containing these columns: order_id, quantity and "
                "unit_price. The selected dataset is not compatible "
                "with sales analysis."
            )

        else:

            try:

                sales_metrics = calculate_sales_metrics(
                    business_dataframe
                )

                business_insights = generate_business_insights(
                    business_dataframe
                )

            except (ValueError, TypeError) as exc:

                st.warning(
                    f"Unable to analyse this sales dataset: {exc}"
                )

            else:

                st.subheader("Sales Performance Overview")

                metric_columns = st.columns(6)

                metric_items = [
                    ("Total Orders", f"{sales_metrics['total_orders']:,}"),
                    ("Units Sold", f"{sales_metrics['total_units_sold']:,}"),
                    ("Gross Sales", f"₦{sales_metrics['gross_sales']:,.2f}"),
                    ("Discounts", f"₦{sales_metrics['discount_amount']:,.2f}"),
                    ("Net Revenue", f"₦{sales_metrics['net_revenue']:,.2f}"),
                    (
                        "Average Order Value",
                        f"₦{sales_metrics['average_order_value']:,.2f}",
                    ),
                ]

                for column, (label, value) in zip(
                    metric_columns,
                    metric_items,
                ):
                    column.metric(label, value)

                st.divider()
                st.subheader("Business Findings")

                if not business_insights:

                    st.info(
                        "No business insights were generated for this dataset."
                    )

                else:

                    for insight in business_insights:

                        with st.container(border=True):

                            st.markdown(f"**{insight.title}**")

                            st.caption(
                                f"Importance: {insight.importance.capitalize()}"
                            )

                            st.write(insight.description)

                            if insight.metric_name:
                                st.caption(
                                    f"{insight.metric_name}: "
                                    f"{insight.metric_value}"
                                )




# ---------------------------------------------------------
# REPORTS AND EXPORTS WORKSPACE
# ---------------------------------------------------------

if st.session_state.active_dataset is not None:

    st.divider()
    st.header("📄 Reports & Exports")

    original_dataframe = st.session_state.active_dataset
    cleaning_result = st.session_state.cleaning_result

    report_options = ["Original Dataset"]

    if cleaning_result is not None:
        report_options.append("Cleaned Dataset")

    selected_report_dataset = st.selectbox(
        "Choose dataset for reports and exports",
        report_options,
        key="reports_exports_dataset",
    )

    if selected_report_dataset == "Cleaned Dataset":
        report_dataframe = cleaning_result.dataframe
        report_cleaning_result = cleaning_result
        report_dataset_type = "Cleaned"
    else:
        report_dataframe = original_dataframe
        report_cleaning_result = None
        report_dataset_type = "Original"

    report_dataset_name = st.session_state.active_dataset_name or (
        "Unnamed dataset"
    )

    st.caption(
        f"Selected: {selected_report_dataset} "
        f"({len(report_dataframe):,} records, "
        f"{len(report_dataframe.columns):,} columns)"
    )

    if report_dataframe.empty or len(report_dataframe.columns) == 0:

        st.warning(
            "Reports and exports require a dataset containing "
            "at least one record and one column."
        )

    else:

        st.subheader("Data Quality Report")

        try:
            quality_profile = profile_dataset(report_dataframe)
            quality_validation = validate_dataset(report_dataframe)

            quality_markdown = generate_data_quality_report(
                quality_profile,
                quality_validation,
                cleaning_result=report_cleaning_result,
                dataset_name=report_dataset_name,
                dataset_type=report_dataset_type,
            )

            quality_html = generate_html_report(
                quality_markdown,
                title="Data Quality Report",
            )

            quality_column_1, quality_column_2 = st.columns(2)

            quality_column_1.download_button(
                "Download Quality Report (Markdown)",
                data=quality_markdown,
                file_name="data_quality_report.md",
                mime="text/markdown",
                key="download_quality_markdown",
            )

            quality_column_2.download_button(
                "Download Quality Report (HTML)",
                data=quality_html,
                file_name="data_quality_report.html",
                mime="text/html",
                key="download_quality_html",
            )

            st.success("Data quality report generated successfully.")

            with st.expander("Preview Data Quality Report"):
                st.markdown(quality_markdown)

        except (ValueError, TypeError, KeyError) as exc:
            st.error(f"Unable to generate the data quality report: {exc}")

        st.divider()
        st.subheader("Business Analysis Report")

        required_sales_columns = {
            "order_id",
            "quantity",
            "unit_price",
        }

        if required_sales_columns.issubset(report_dataframe.columns):

            try:
                report_sales_metrics = calculate_sales_metrics(
                    report_dataframe
                )

                report_business_insights = generate_business_insights(
                    report_dataframe
                )

                business_markdown = generate_business_report(
                    sales_metrics=report_sales_metrics,
                    insights=report_business_insights,
                    dataset_name=report_dataset_name,
                    dataset_type=report_dataset_type,
                )

                business_html = generate_html_report(
                    business_markdown,
                    title="Business Analysis Report",
                )

                business_column_1, business_column_2 = st.columns(2)

                business_column_1.download_button(
                    "Download Business Report (Markdown)",
                    data=business_markdown,
                    file_name="business_analysis_report.md",
                    mime="text/markdown",
                    key="download_business_markdown",
                )

                business_column_2.download_button(
                    "Download Business Report (HTML)",
                    data=business_html,
                    file_name="business_analysis_report.html",
                    mime="text/html",
                    key="download_business_html",
                )

                with st.expander("Preview Business Analysis Report"):
                    st.markdown(business_markdown)

            except (ValueError, TypeError, KeyError) as exc:
                st.warning(
                    f"Business report unavailable for this dataset: {exc}"
                )

        else:
            st.info(
                "Business reports are unavailable because this dataset "
                "does not contain the required sales columns: "
                "order_id, quantity and unit_price."
            )

        st.divider()
        st.subheader("Dataset Export")

        export_column_1, export_column_2 = st.columns(2)

        try:
            with tempfile.TemporaryDirectory() as temporary_directory:

                csv_path = export_dataframe_csv(
                    report_dataframe,
                    Path(temporary_directory) / "dataset.csv",
                )

                excel_path = export_dataframe_excel(
                    report_dataframe,
                    Path(temporary_directory) / "dataset.xlsx",
                )

                csv_data = csv_path.read_bytes()
                excel_data = excel_path.read_bytes()

            export_column_1.download_button(
                "Download Dataset (CSV)",
                data=csv_data,
                file_name="dataset.csv",
                mime="text/csv",
                key="download_dataset_csv",
            )

            export_column_2.download_button(
                "Download Dataset (Excel)",
                data=excel_data,
                file_name="dataset.xlsx",
                mime=(
                    "application/vnd.openxmlformats-officedocument."
                    "spreadsheetml.sheet"
                ),
                key="download_dataset_excel",
            )

        except (ValueError, TypeError, OSError) as exc:
            st.error(f"Unable to export the dataset: {exc}")

        st.divider()
        st.subheader("Statistical Summary Export")

        try:
            numeric_statistics = calculate_numeric_statistics(
                report_dataframe
            )

            categorical_statistics = calculate_categorical_statistics(
                report_dataframe
            )

            statistics_payload = {
                "dataset": {
                    "name": report_dataset_name,
                    "selection": report_dataset_type,
                    "records": len(report_dataframe),
                    "columns": len(report_dataframe.columns),
                },
                "numerical_statistics": (
                    numeric_statistics.reset_index().to_dict(
                        orient="records"
                    )
                ),
                "categorical_statistics": {
                    column: dataframe.to_dict(orient="records")
                    for column, dataframe in categorical_statistics.items()
                },
            }

            if required_sales_columns.issubset(report_dataframe.columns):
                try:
                    statistics_payload["sales_metrics"] = (
                        calculate_sales_metrics(report_dataframe)
                    )
                except (ValueError, TypeError):
                    pass

            with tempfile.TemporaryDirectory() as temporary_directory:

                statistics_path = export_statistics_json(
                    statistics_payload,
                    Path(temporary_directory) / "statistics.json",
                )

                statistics_data = statistics_path.read_bytes()

            st.download_button(
                "Download Statistical Summary (JSON)",
                data=statistics_data,
                file_name="data_statistics.json",
                mime="application/json",
                key="download_statistics_json",
            )

        except (ValueError, TypeError, KeyError, OSError) as exc:
            st.error(f"Unable to export statistical summaries: {exc}")


# ---------------------------------------------------------
# FOOTER
# ---------------------------------------------------------

st.divider()

st.caption(
    "DataInsight | A modular data analysis and reporting system"
)
