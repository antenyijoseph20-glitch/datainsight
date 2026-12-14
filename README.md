# DataInsight

**A data analysis workspace for inspecting, cleaning, and reporting on CSV and Excel datasets.**

## 1. Project Overview

DataInsight provides two interfaces over shared Python data-processing modules: a Streamlit analysis workbench and an authenticated React dashboard backed by FastAPI. Users can upload datasets, inspect their quality, apply explicit cleaning operations, review descriptive statistics, and download reports or cleaned copies.

The authenticated dashboard uses Supabase Auth and Storage, with PostgreSQL metadata managed through SQLAlchemy and Alembic. Dataset processing is performed on downloaded in-memory copies; source files are not overwritten.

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

Supported upload formats are CSV and Excel `.xlsx`.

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

The dashboard provides configurable cleaning operations.

**Missing Value Management**
- Identify missing values.
- Calculate missing value percentages.
- Remove rows with missing values when appropriate.
- Fill selected missing values with a user-specified value.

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

### 3.9 Authenticated Dashboard

The React dashboard includes account registration, sign-in, password recovery, account settings, and a private dataset workspace. From **Analysis**, open the dataset list and choose **Analyze** to review:

- Dataset dimensions, missing values, and duplicate rows.
- Per-column types, completeness, and unique-value counts.
- Descriptive statistics for numerical columns.
- The most frequent values in categorical columns.
- Data-quality observations.

Analysis is read-only and only runs for datasets owned by the signed-in user. The API retrieves the file through the user's Supabase Storage access token; it does not change the stored dataset.

Choose **Clean** to configure whitespace trimming, column-name normalization, duplicate removal, missing-value handling, type conversion, and IQR outlier flags. The dashboard previews the result before offering a cleaned CSV download; the uploaded file is never overwritten, and outliers are only flagged.

Use **HTML report** or **Markdown** on a dataset to download its data-quality report, including profiling and validation results. Analysis, cleaning previews, and report downloads are recorded in the signed-in user's activity history.

The dashboard currently supports profile and data-quality reports. The Streamlit workbench includes additional charts and exploratory-analysis utilities.

## 4. Application Architecture

DataInsight is organized into a web application, API, and reusable processing package.

**Web dashboard**: React, TypeScript, and Vite provide account, dataset, cleaning, and report workflows.

**API and persistence**: FastAPI verifies Supabase access tokens, authorizes dataset ownership, uses PostgreSQL through SQLAlchemy, and stores uploaded files in Supabase Storage.

**Data processing package**: Pandas-based modules load, validate, profile, clean, analyze, visualize, and report on datasets.

**Streamlit workbench**: A local interface for exploring the underlying analysis and visualization modules.

## 5. Technology Stack

| Technology | Purpose |
|---|---|
| Python 3.12+ | API, data processing, and Streamlit workbench |
| Pandas and NumPy | Data manipulation and analysis |
| Matplotlib and Seaborn | Data visualization |
| FastAPI and SQLAlchemy | API and persistence |
| PostgreSQL and Supabase | Metadata, authentication, and file storage |
| React, TypeScript, and Vite | Authenticated web dashboard |
| Pytest and ESLint | Automated tests and frontend linting |

## 6. Project Structure

```text
datainsight/
├── app.py                         # Streamlit workbench
├── backend/
│   ├── app/
│   │   ├── api/v1/endpoints/      # Auth, datasets, activity, health
│   │   ├── core/                  # Settings and token security
│   │   ├── database/              # SQLAlchemy session
│   │   ├── models/                # Users, datasets, activity runs
│   │   ├── schemas/
│   │   └── services/
│   └── migrations/
├── frontend/
│   └── src/                       # React dashboard
├── src/
│   └── datainsight/               # Reusable processing package
├── tests/
│   ├── backend/
│   └── test_*.py
├── docs/
└── README.md
```

## 7. Installation and Setup

### Prerequisites

- Python 3.12 or later.
- Node.js 20.19+ or 22.12+ and npm.
- PostgreSQL database.
- Supabase project with Auth and a private Storage bucket.
- Git.

### Clone the Repository

```bash
git clone https://github.com/antenyijoseph20-glitch/datainsight.git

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
pip install -e ".[dev]"
```

### Run the Streamlit Workbench

```bash
streamlit run app.py
```

### Run the Authenticated Web Dashboard

Copy `.env.example` to `.env` and set `DATABASE_URL`, `SUPABASE_URL`, `SUPABASE_ANON_KEY`, and `SUPABASE_STORAGE_BUCKET`. The Storage bucket must be private and accessible to the signed-in user's Supabase access token. Set `FRONTEND_ORIGINS` if the dashboard is served from a different origin.

Apply database migrations and start the API:

```bash
alembic upgrade head
uvicorn backend.app.main:app --reload
```

In `frontend/.env.local`, set `VITE_API_BASE_URL` to `http://127.0.0.1:8000/api/v1` and provide `VITE_SUPABASE_URL` and `VITE_SUPABASE_PUBLISHABLE_KEY`. Configure the Supabase Auth redirect URLs to include the frontend's local origin. Start the frontend in a second terminal:

```bash
cd frontend
npm ci
npm run dev
```

## 8. Using the Dashboard

1. Create an account or sign in.
2. Upload a CSV or `.xlsx` dataset (maximum 50 MB).
3. Open **Analysis** to review its profile and data-quality observations.
4. Open **Data cleaning** to choose operations, inspect the preview, and download a cleaned CSV copy.
5. Use **Reports** to download an HTML or Markdown quality report.
6. Review saved activity on the overview page or update your profile and password under **Settings**.

## 9. Data Integrity and Reliability

DataInsight is designed to preserve the integrity of uploaded datasets.

The application:

- Preserves the original uploaded dataset.
- Performs cleaning on a separate working copy.
- Records completed analyses, cleaning previews, and report downloads per user.
- Reports the number of records affected by cleaning.
- Handles invalid and missing values safely.
- Avoids deleting potential outliers without user authorization.
- Provides meaningful error messages.

## 10. Testing and Quality Assurance

Automated tests use Pytest for the Python package and backend. The React application is type-checked and built with Vite, then linted with ESLint.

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

Run the Python tests:

```bash
pytest -v
```

Run frontend checks:

```bash
cd frontend
npm ci
npm run build
npm run lint
```

## 11. Future Improvements

Potential future extensions include:

- Support for additional dataset formats.
- Advanced data quality checks.
- Interactive dashboard customization.
- Larger dataset processing.
- Machine learning integration.
- Predictive analytics.
- Scheduled analysis and reporting.

These extensions will be considered after the core application is stable.

## 12. Project Goals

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

## 13. Ownership and Licensing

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