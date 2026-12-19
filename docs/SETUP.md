# Local setup and reproducibility

This guide targets the documented November 2026 dataset snapshot and Windows / SQL Server Express with Windows Integrated Authentication. It deliberately separates the exploratory notebooks from schema creation and data loading. Never run the schema export or SQL notebook reload cells in a database that contains work you want to keep.

## Prerequisites

- Python 3.11 (the original environment used Python 3.11.7).
- SQL Server Express and SQL Server Management Studio (SSMS); use a compatible SQL Server version that supports the exported index options.
- ODBC Driver 17 for SQL Server (or a compatible supported installed driver, configured via the environment variable below).
- Access to the original dataset per its provider's terms.

In PowerShell, at the repository root:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
python -m pip check
```

If activation is unavailable, you can invoke `.\.venv\Scripts\python.exe` directly. The pinned versions are those reported in the working original environment; a fresh install must be verified.

## 1. Acquire and preprocess the dataset

Download the November 2026 DPIIT startup recognition details snapshot from [Dataful](https://dataful.in/datasets/15737/), subject to its terms. It has nine source columns and 250,034 data rows; a CSV from a different revision may have a different schema or count.

```powershell
New-Item -ItemType Directory -Force data/raw, data/silver | Out-Null
```

Place the CSV at `data/raw/startups_dataset.csv`.

Open the notebooks in the project virtual environment. Execute from the repository's **notebooks directory** (Jupyter kernel working directory), because the historical notebooks use project-relative paths. For example, from the repository root:

```powershell
Set-Location notebooks
python -m jupyter notebook
```

Run these data exploration/transformation notebooks in order, using the selected project's Python kernel:

1. `01_dataset_understanding.ipynb` — inspect source shape, missingness and quality.
2. `02_data_cleaning_preprocessing.ipynb` — produces `data/silver/startups_silver_cleaned.csv`.
3. `03_feature_engineering.ipynb` — produces `data/silver/startups_feature_engineered.csv`.

Run each transformation notebook sequentially and check its validation results. The final feature-engineered output should have 250,033 rows and 23 columns for the intended snapshot. Do not substitute a different dataset without reviewing its features and schema.

**Do not Run All in notebooks 04 or 05 as an installation step.** Notebook 04 includes DROP TABLE, TRUNCATE TABLE, historical schema changes, separate committed insertion batches and view creation statements. Its SQL development history is valuable for analysis, but replaying it after the schema export can replace data and remove indexes.

Return to the repository root (`Set-Location ..` if currently inside `notebooks`).

## 2. CSV preflight (no database writes)

```powershell
python load_data.py --check
python -m unittest discover -s tests -p test_load_data.py
```

The loader checks the snapshot row counts, expected column names, SQL-compatible text lengths, date/integer fields, duplicate counts and Silver recognition status totals. The check-only command opens **no database connection**. If it fails, resolve the specific issue instead of bypassing it.

## 3. Create a fresh database

Use SSMS with Windows Authentication. For a reproducibility test, create a **new** database named `StartupEcoSystemDB_ReproTest` rather than modifying the original database.

Open a new query in SSMS, connect to the intended local SQL Server, and execute this only if the test database name is unused:

```sql
CREATE DATABASE StartupEcoSystemDB_ReproTest;
```

Select the newly created database in the SSMS database dropdown. Open `sql/database_schema_export.sql`, again verify the correct empty database is selected, and execute the full export once. The export contains object definitions and does **not** create or select a database itself. Review the Messages tab for errors before proceeding.

The schema should include 3 project schemas, 13 tables, 10 Gold views, 3 stored procedures and 6 explicitly scripted indexes. All source and serving tables should initially be empty.

## 4. Configure the connection and load Bronze / Silver

In the same PowerShell terminal used for subsequent Python commands:

```powershell
$env:STARTUP_DB_DRIVER = 'ODBC Driver 17 for SQL Server'
$env:STARTUP_DB_SERVER = '.\SQLEXPRESS'
$env:STARTUP_DB_NAME = 'StartupEcoSystemDB_ReproTest'
```

Adjust the server name or driver locally if required. These values do not need to be committed. The connection uses the Windows identity; do not place personal passwords in notebooks or source code.

For a fresh test database only:

```powershell
python load_data.py --commit --database StartupEcoSystemDB_ReproTest
```

This separately prepared loader refuses nonempty Bronze or Silver tables, inserts in batches inside one database transaction, and reconciles both counts and Silver statuses before commit. It never drops or truncates tables. A failure before commit should leave the data uncommitted; test that property in the separate database. Verify the successful load in SSMS:

```sql
SELECT DB_NAME() AS current_database;
SELECT COUNT_BIG(*) AS bronze_records FROM bronze.startups_raw;
SELECT COUNT_BIG(*) AS silver_records FROM silver.startups_feature_engineered;
SELECT recognition_status, COUNT_BIG(*) AS records
FROM silver.startups_feature_engineered
GROUP BY recognition_status;
```

Expected counts: Bronze 250,034; Silver 250,033; APPROVE 232,855; CANCELLED 2,914; EXPIRED 14,264.

## 5. Initialize the Gold serving layer

Keep the dashboard stopped while refreshing. In the same PowerShell session with the test database selected:

```powershell
python refresh_gold.py --dry-run
```

Review the output: execute all four stages and 15 validation checks, with rollback reported. Then, only if the dry run is successful:

```powershell
python refresh_gold.py --commit
```

The commit mode populates the dimensions and Gold serving aggregates after successful validation. This step requires a populated Silver layer; a schema-only database is insufficient.

## 6. Launch and verify

```powershell
python dashboard/app.py
```

Open http://127.0.0.1:8050/. For the unfiltered snapshot, verify 250,033 records and 93.13% approved. Verify the 11 financial years, 36 states/union territories and 56 industries in filter options. Exercise navigation, year/state/industry/status filtering, reset, the map metric controls, and no-result states.

Original dashboard asset preparation is already represented by the checked-in GeoJSON files. To rebuild the optimized asset locally when required, see `prepare_map_asset.py` and the map attribution document.

For the original working database rather than this test environment, stop the dashboard and reset the environment variable explicitly:

```powershell
$env:STARTUP_DB_NAME = 'StartupEcoSystemDB'
```

Reopen the application only after selecting the intended database. Environment variables configured in PowerShell apply to that session and its child processes.

## Verification scope

The original working application and Gold pipeline were tested locally. The four uploaded notebooks and schema were reviewed statically, and the added loader has isolated synthetic checks. The clean install, complete notebook replay, SQL Server insertion, and transaction behavior of this new loader still require execution against a fresh local test database. Do not describe those steps as fully validated until that test passes.

The raw and processed CSVs, saved notebook outputs, virtual environment and generated previews are intentionally not distributed.
