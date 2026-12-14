# DataInsight – Data Analysis and Reporting System

**A Python-powered data analysis application for loading, inspecting, cleaning, analyzing, and visualizing datasets using Pandas.**

## 1. Project Overview

DataInsight is a modular data analysis application developed with Python and Pandas. It enables users to upload datasets, evaluate their quality, perform data cleaning operations, calculate descriptive statistics, identify meaningful patterns, and generate analysis reports.

The application is designed to simplify the process of transforming raw datasets into structured, understandable, and useful information.

It combines data preprocessing, exploratory data analysis (EDA), statistical calculations, data visualization, and automated reporting in one application.

## 2. Project Objectives

The primary objectives are to:

- Load and process structured datasets.
- Identify missing values, duplicate records, and inconsistent data.
- Apply configurable data cleaning operations.
- Calculate descriptive statistics for numerical and categorical variables.
- Examine distributions and relationships between variables.
- Identify potential anomalies and meaningful data patterns.
- Generate informative visualizations.
- Produce downloadable analysis reports and cleaned datasets.

## 3. Core Features

### 3.1 Dataset Upload and Loading

Support for:

- CSV files.
- Excel files (`.xlsx` and `.xls`).

Features include:

- File format validation.
- Dataset loading with Pandas.
- Empty dataset detection.
- Encoding error handling.
- Dataset preview.
- Clear error messages for invalid files.

### 3.2 Dataset Inspection and Profiling

Automatically examine uploaded datasets and provide:

- Total number of rows and columns.
- Column names.
- Column data types.
- Dataset memory usage.
- Missing value counts.
- Missing value percentages.
- Duplicate record counts.
- Unique values per column.
- Numerical and categorical column identification.

### 3.3 Data Cleaning

Provide configurable cleaning operations.

**Missing Value Management**
- Identify missing values.
- Calculate missing value percentages.
- Remove rows with missing values when appropriate.
- Fill numerical missing values using mean or median.
- Fill categorical missing values using mode or a specified value.

**Duplicate Management**
- Identify duplicate records.
- Display duplicate counts.
- Remove duplicate records when selected.

**Data Type Management**
- Detect potential data type inconsistencies.
- Convert compatible columns.
- Handle invalid conversions safely.

**Column and Text Standardization**
- Standardize column names.
- Remove unnecessary leading and trailing whitespace.
- Normalize text formatting where appropriate.

**Outlier Detection**
- Identify potential outliers using statistical methods.
- Use the Interquartile Range (IQR) method.
- Flag unusual values for review without automatically deleting them.

### 3.4 Statistical Analysis

**Numerical Statistics**

Calculate:
- Mean.
- Median.
- Mode.
- Standard deviation.
- Variance.
- Minimum and maximum.
- Range.
- Quartiles.
- Percentiles.
- Distribution summaries.

**Categorical Statistics**

Calculate:
- Frequency distributions.
- Unique category counts.
- Most frequent values.
- Category percentages.
- Missing category counts.

### 3.5 Exploratory Data Analysis

Provide tools for exploring datasets and identifying patterns.

Analysis includes:
- Numerical distributions.
- Categorical distributions.
- Relationships between numerical variables.
- Correlation analysis.
- Potential anomalies.
- Comparative analysis between selected variables.

### 3.6 Data Visualization

Generate visual representations of dataset characteristics.

Supported visualizations:

- Histograms.
- Bar charts.
- Box plots.
- Scatter plots.
- Correlation heatmaps.
- Distribution charts.

Visualizations should include appropriate titles, axis labels, and readable formatting.

### 3.7 Automated Data Insights

Generate rule-based observations from the analysis results.

Examples:

- Columns with high missing-value percentages.
- Categories with the highest frequencies.
- Numerical variables with unusually wide distributions.
- Potential outliers.
- Strong positive or negative numerical correlations.
- Important differences in observed distributions.

Insights must be based on calculated results and must not present correlation as proof of causation.

### 3.8 Reporting and Exporting

Allow users to export:

- Cleaned datasets in CSV format.
- Statistical summaries in CSV and JSON formats.
- Data quality reports.
- Analysis reports in Markdown or HTML.
- Visualizations in PNG format.

Reports should contain dataset information, cleaning summaries, statistical results, and generated observations.

### 3.9 Authenticated Dashboard Analysis

The React dashboard includes an authenticated dataset workspace. From **Analysis**, open the dataset list and choose **Analyze** to review:

- Dataset dimensions, missing values, and duplicate rows.
- Per-column types, completeness, and unique-value counts.
- Descriptive statistics for numerical columns.
- The most frequent values in categorical columns.
- Data-quality observations.

Analysis is read-only and only runs for datasets owned by the signed-in user. The API retrieves the file through the user's Supabase Storage access token; it does not change the stored dataset.

Choose **Clean** to configure whitespace trimming, column-name normalization, duplicate removal, missing-value handling, type conversion, and IQR outlier flags. The dashboard previews the result before offering a cleaned CSV download; the uploaded file is never overwritten, and outliers are only flagged.

Use **HTML report** or **Markdown** on a dataset to download its data-quality report, including profiling and validation results.

## 4. Application Architecture

DataInsight follows a modular architecture with separation of responsibilities.

**Application Layer**
- Provides the user interface.
- Coordinates the analysis workflow.
- Manages user-selected options.

**Data Processing Layer**
- Loads datasets.
- Validates input files.
- Profiles dataset quality.
- Performs data cleaning.

**Analysis Layer**
- Calculates descriptive statistics.
- Examines distributions.
- Generates rule-based observations.

**Visualization Layer**
- Produces charts and statistical graphics.

**Reporting Layer**
- Generates reports.
- Exports cleaned datasets and analysis results.

## 5. Technology Stack

| Technology | Purpose |
|---|---|
| Python | Application development |
| Pandas | Data manipulation and analysis |
| NumPy | Numerical computations |
| Matplotlib | Data visualization |
| Seaborn | Statistical visualization |
| Streamlit | Interactive user interface |
| OpenPyXL | Excel file processing |
| Pytest | Automated testing |

## 6. Project Structure

```text
datainsight/
├── app.py
├── config.py
├── requirements.txt
├── pyproject.toml
├── README.md
├── .gitignore
│
├── data/
│   ├── raw/
│   ├── processed/
│   └── sample/
│
├── src/
│   └── datainsight/
│       ├── data/
│       │   ├── loader.py
│       │   ├── validator.py
│       │   ├── profiler.py
│       │   └── cleaner.py
│       │
│       ├── analysis/
│       │   ├── statistics.py
│       │   └── insights.py
│       │
│       ├── visualization/
│       │   └── charts.py
│       │
│       ├── reporting/
│       │   ├── report_generator.py
│       │   └── exporter.py
│       │
│       └── utils/
│           ├── logging_config.py
│           └── exceptions.py
│
├── tests/
│   ├── conftest.py
│   ├── test_loader.py
│   ├── test_validator.py
│   ├── test_profiler.py
│   ├── test_cleaner.py
│   ├── test_statistics.py
│   ├── test_insights.py
│   └── test_exporter.py
│
├── docs/
│   ├── architecture.md
│   └── cleaning_strategy.md
│
└── logs/
```

## 7. Installation and Setup

### Prerequisites

- Python 3.12 or later.
- pip package manager.
- Git.

### Clone the Repository

```bash
git clone https://github.com/your-username/datainsight.git

cd datainsight
```

### Create a Virtual Environment

```bash
python3 -m venv venv
```

Activate the environment on Linux:

```bash
source venv/bin/activate
```

### Install Dependencies

```bash
pip install -r requirements.txt
pip install -e .
```

### Run the Application

```bash
streamlit run app.py
```

### Run the Authenticated Web Dashboard

Configure the backend environment using `.env.example`, including the database and Supabase Auth/Storage credentials, then apply database migrations:

```bash
alembic upgrade head
uvicorn backend.app.main:app --reload
```

In `frontend/.env.local`, set `VITE_API_BASE_URL` to `http://127.0.0.1:8000/api/v1` and provide `VITE_SUPABASE_URL` and `VITE_SUPABASE_PUBLISHABLE_KEY`. Start the frontend in a second terminal:

```bash
cd frontend
npm ci
npm run dev
```

## 8. Application Usage

1. Launch the application.
2. Upload a CSV or Excel dataset.
3. Review the dataset preview.
4. Examine the data quality report.
5. Select the cleaning operations required.
6. Execute data cleaning.
7. Review the cleaning summary.
8. Explore statistical analysis results.
9. Examine automatically generated observations.
10. View the visualizations.
11. Export the cleaned dataset and analysis reports.

## 9. Data Integrity and Reliability

DataInsight is designed to preserve the integrity of uploaded datasets.

The application will:

- Preserve the original uploaded dataset.
- Perform cleaning on a separate working copy.
- Record cleaning operations.
- Report the number of records affected by cleaning.
- Handle invalid and missing values safely.
- Avoid deleting potential outliers without user authorization.
- Provide meaningful error messages.

## 10. Testing and Quality Assurance

Automated tests will be implemented using Pytest.

Testing will cover:

- Dataset loading.
- File validation.
- Data profiling.
- Missing value detection.
- Duplicate detection and removal.
- Data type conversion.
- Statistical calculations.
- Insight generation.
- Report generation.
- Export functionality.

The application should also be tested with datasets containing missing values, duplicate records, mixed data types, constant columns, and unusual numerical values.

Run tests using:

```bash
pytest -v
```

## 11. Development Roadmap

**Phase 1 – Project Foundation**
- Establish project structure.
- Configure dependencies.
- Implement application configuration.
- Prepare sample datasets.

**Phase 2 – Data Loading and Validation**
- Implement CSV and Excel loading.
- Implement file validation.
- Implement dataset profiling.

**Phase 3 – Data Cleaning**
- Implement missing value management.
- Implement duplicate detection.
- Implement data type conversion.
- Implement text standardization.
- Implement outlier detection.

**Phase 4 – Statistical Analysis**
- Implement numerical statistics.
- Implement categorical statistics.
- Implement exploratory analysis.

**Phase 5 – Automated Insights**
- Implement rule-based observations.
- Implement correlation analysis.
- Implement anomaly reporting.

**Phase 6 – Data Visualization**
- Implement statistical charts.
- Implement distribution visualizations.
- Implement correlation heatmaps.

**Phase 7 – Reporting and Exporting**
- Implement analysis reports.
- Implement dataset exports.
- Implement statistical result exports.

**Phase 8 – User Interface**
- Build the Streamlit dashboard.
- Integrate all application modules.
- Implement dataset upload and interactive analysis.

**Phase 9 – Testing and Documentation**
- Complete automated tests.
- Resolve identified issues.
- Validate application behaviour.
- Finalize documentation.

## 12. Future Improvements

Potential future extensions include:

- Support for additional dataset formats.
- Advanced data quality checks.
- Interactive dashboard customization.
- Larger dataset processing.
- Machine learning integration.
- Predictive analytics.
- Database connectivity.
- Scheduled analysis and reporting.

These extensions will be considered after the core application is stable.

## 13. Project Goals

DataInsight aims to demonstrate practical software engineering and data analysis capabilities through a structured Python application.

It provides practical experience in:

- Python application development.
- Pandas and NumPy.
- Data preprocessing.
- Exploratory data analysis.
- Descriptive statistics.
- Data visualization.
- Automated testing.
- Software architecture.
- Technical documentation.

## 14. Ownership and Licensing

DataInsight is an independently developed software product created and maintained by **Antenyi Joseph Ochohepo**.

The original work is copyrighted by its respective creator. The DataInsight Community Edition is distributed under the MIT License.

### Community Edition

You may use, copy, modify, merge, publish, distribute, sublicense, and sell copies of the Community Edition, subject to the conditions of the MIT License.

See the [LICENSE](LICENSE) file for the complete licence terms.

### Commercial Development

DataInsight may also offer separately licensed proprietary extensions, premium features, business integrations, deployment services, and technical support.

The MIT licence continues to apply to all code released under it. Third-party libraries and components remain subject to their respective licences and attribution requirements.

### Copyright and Contributions

External contributions must comply with the project's contribution guidelines and applicable licensing terms. Separate contributor permissions may be required before contributions can be included in separately licensed commercial products.

---

**DataInsight – Turning Raw Data into Useful Information.**