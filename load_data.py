"""Load the documented November 2026 Bronze/Silver snapshot into empty SQL tables.

Default/--check: validate both CSVs locally, without opening a database connection.
--commit --database NAME: insert into the explicitly selected, empty database.
The SQL schema must already exist. This script never drops or truncates tables.
"""
from __future__ import annotations

import argparse
import os
from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parent

# Column widths reflect sql/database_schema_export.sql (NVARCHAR lengths).
BRONZE_TEXT = {
    "recognition_financial_year": 20, "state": 150, "city": 600,
    "industry": 150, "sector": 200, "current_stage": 100,
    "incorporation_date": 30, "entity_name": 300, "recognition_status": 50,
}
SILVER_TEXT = {
    "recognition_financial_year": 20, "state": 100, "city": 600,
    "industry": 100, "sector": 100, "current_stage": 50,
    "incorporation_date": 20, "entity_name": 150, "recognition_status": 30,
    "city_quality_flag": 30, "incorporation_date_quality_flag": 30,
    "incorporation_timing_category": 50, "startup_age_category": 30,
    "recognition_timing_category": 60, "startup_age_category_completed": 30,
}

DATE_COLUMNS = (
    "incorporation_date_parsed", "financial_year_start", "financial_year_end",
)
INT_COLUMNS = (
    "incorporation_year", "recognition_year", "years_to_recognition",
    "startup_age_years", "startup_age_years_at_fy_end",
)
SILVER_COLUMNS = (
    *BRONZE_TEXT,
    "city_quality_flag", "incorporation_date_quality_flag",
    "incorporation_date_parsed", "financial_year_end",
    "incorporation_year", "recognition_year", "years_to_recognition",
    "financial_year_start", "incorporation_timing_category",
    "startup_age_years", "startup_age_years_at_fy_end", "startup_age_category",
    "recognition_timing_category", "startup_age_category_completed",
)
BRONZE_COLUMNS = tuple(BRONZE_TEXT)
EXPECTED_COUNTS = (250_034, 250_033)
EXPECTED_STATUS = {"APPROVE": 232_855, "CANCELLED": 2_914, "EXPIRED": 14_264}
TABLES = ("[bronze].[startups_raw]", "[silver].[startups_feature_engineered]")


def read_frame(path: Path, columns: tuple[str, ...], widths: dict[str, int]) -> pd.DataFrame:
    """Use explicit CSV/SQL column mapping and preserve SQL NULL values."""
    frame = pd.read_csv(path, dtype="string", encoding="utf-8-sig")
    missing = set(columns) - set(frame.columns)
    extra = set(frame.columns) - set(columns)
    if missing or extra or len(frame.columns) != len(columns):
        raise ValueError(f"{path.name}: missing columns {sorted(missing)}; unexpected columns {sorted(extra)}")
    frame = frame.loc[:, list(columns)].copy()

    for name, width in widths.items():
        # SQL Server NVARCHAR(n) is measured in UTF-16 code units.
        lengths = frame[name].dropna().map(lambda value: len(value.encode("utf-16-le")) // 2)
        if not lengths.empty and int(lengths.max()) > width:
            raise ValueError(f"{path.name}: {name} exceeds NVARCHAR({width}); no values truncated.")

    if columns == SILVER_COLUMNS:
        for name in DATE_COLUMNS:
            # Same conversion used in notebook 04; invalid date strings fail.
            frame[name] = pd.to_datetime(frame[name], errors="raise").dt.date
        for name in INT_COLUMNS:
            numeric = pd.to_numeric(frame[name], errors="raise")
            non_null = numeric.dropna()
            if ((non_null % 1) != 0).any() or (non_null < -2147483648).any() or (non_null > 2147483647).any():
                raise ValueError(f"{path.name}: {name} contains non-integer or out-of-range INT values.")
            frame[name] = numeric.astype("Int64")

    return frame.astype(object).where(pd.notna(frame), None)


def status_counts(frame: pd.DataFrame) -> dict:
    return {str(key): int(value) for key, value in frame["recognition_status"].value_counts(dropna=False).items()}


def validate_snapshot(bronze: pd.DataFrame, silver: pd.DataFrame) -> None:
    if (len(bronze), len(silver)) != EXPECTED_COUNTS:
        raise ValueError(
            f"Unexpected snapshot counts: {len(bronze):,} Bronze / {len(silver):,} Silver. "
            f"This loader targets {EXPECTED_COUNTS[0]:,} / {EXPECTED_COUNTS[1]:,}. "
            "Review the dataset revision and preprocessing before loading."
        )
    if int(bronze.duplicated().sum()) != 1 or int(silver.duplicated().sum()) != 0:
        raise ValueError("Duplicate-count validation failed for the documented snapshot.")
    if status_counts(silver) != EXPECTED_STATUS:
        raise ValueError("Silver recognition status counts do not match the documented snapshot.")


def insert_frame(cursor, table: str, columns: tuple[str, ...], frame: pd.DataFrame, batch_size: int = 5000) -> None:
    # Table and column identifiers are fixed, trusted constants, never user input.
    column_sql = ", ".join(f"[{name}]" for name in columns)
    placeholders = ", ".join("?" for _ in columns)
    statement = f"INSERT INTO {table} ({column_sql}) VALUES ({placeholders})"
    cursor.fast_executemany = True
    for start in range(0, len(frame), batch_size):
        batch = list(frame.iloc[start:start + batch_size].itertuples(index=False, name=None))
        cursor.executemany(statement, batch)
        print(f"{table}: staged {min(start + len(batch), len(frame)):,}/{len(frame):,}", flush=True)


def load_database(bronze: pd.DataFrame, silver: pd.DataFrame, expected_db: str) -> None:
    import pyodbc

    driver = os.getenv("STARTUP_DB_DRIVER", "ODBC Driver 17 for SQL Server")
    server = os.getenv("STARTUP_DB_SERVER", r".\SQLEXPRESS")
    database = os.getenv("STARTUP_DB_NAME", "StartupEcoSystemDB")
    if database.casefold() != expected_db.casefold():
        raise ValueError("Explicit --database must match STARTUP_DB_NAME. No connection opened.")
    if database.casefold() in {"master", "model", "msdb", "tempdb"}:
        raise ValueError("System databases are not valid targets.")
    connection_string = (
        f"DRIVER={{{driver}}};SERVER={server};DATABASE={database};Trusted_Connection=yes;"
    )
    connection = pyodbc.connect(connection_string, autocommit=False)
    cursor = connection.cursor()
    try:
        cursor.execute("SET XACT_ABORT ON; SET NOCOUNT ON;")
        cursor.execute("SELECT DB_NAME();")
        actual_db = cursor.fetchone()[0]
        if actual_db.casefold() != expected_db.casefold():
            raise ValueError("Connected database does not match the explicitly selected target.")

        # Lock both target tables in a fixed order for this transaction. Refuse
        # to modify any previously populated source tables.
        for table in TABLES:
            cursor.execute(f"SELECT COUNT_BIG(*) FROM {table} WITH (TABLOCKX, HOLDLOCK);")
            if int(cursor.fetchone()[0]) != 0:
                raise ValueError(f"{table} is not empty. Refusing to overwrite existing data.")

        print(f"Loading empty database: {actual_db}", flush=True)
        insert_frame(cursor, TABLES[0], BRONZE_COLUMNS, bronze)
        insert_frame(cursor, TABLES[1], SILVER_COLUMNS, silver)

        # Reconcile both tables within the same transaction, before committing.
        for table, expected in zip(TABLES, EXPECTED_COUNTS):
            cursor.execute(f"SELECT COUNT_BIG(*) FROM {table};")
            if int(cursor.fetchone()[0]) != expected:
                raise ValueError(f"{table}: SQL count does not match source.")
        cursor.execute(
            f"SELECT recognition_status, COUNT_BIG(*) FROM {TABLES[1]} GROUP BY recognition_status;"
        )
        actual_status = {str(row[0]): int(row[1]) for row in cursor.fetchall()}
        if actual_status != EXPECTED_STATUS:
            raise ValueError("SQL Silver recognition status reconciliation failed.")

        connection.commit()
        print("BRONZE AND SILVER LOAD COMMITTED SUCCESSFULLY")
    except BaseException:
        connection.rollback()
        raise
    finally:
        cursor.close()
        connection.close()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="Validate CSVs only (default).")
    mode.add_argument("--commit", action="store_true", help="Load into a fresh, empty SQL database.")
    parser.add_argument("--database", help="Required with --commit; must match STARTUP_DB_NAME.")
    args = parser.parse_args()
    if args.commit and not args.database:
        parser.error("--commit requires --database NAME")
    try:
        bronze = read_frame(ROOT / "data/raw/startups_dataset.csv", BRONZE_COLUMNS, BRONZE_TEXT)
        silver = read_frame(ROOT / "data/silver/startups_feature_engineered.csv", SILVER_COLUMNS, SILVER_TEXT)
        validate_snapshot(bronze, silver)
        print(f"Bronze: {len(bronze):,} rows / {len(bronze.columns)} columns")
        print(f"Silver: {len(silver):,} rows / {len(silver.columns)} columns")
        print("Silver recognition status:", status_counts(silver))
        print("CSV PREFLIGHT: PASSED")
        if args.commit:
            load_database(bronze, silver, args.database)
        else:
            print("CHECK ONLY: No database connection opened; no files modified.")
        return 0
    except Exception as exc:
        # Avoid dumping source rows or a connection string on error.
        # Explicit validation errors contain schema/count context only; other
        # parser/ODBC exceptions may contain record values or machine details.
        if isinstance(exc, FileNotFoundError):
            print("ERROR: A required CSV is missing. See docs/SETUP.md.")
        elif type(exc) is ValueError and str(exc).startswith((
            "Unexpected snapshot counts:", "Duplicate-count", "Silver recognition",
            "Explicit --database", "System databases", "Connected database", "[bronze]",
            "[silver]", "SQL Silver", "startups_dataset.csv:", "startups_feature_engineered.csv:"
        )):
            print(f"ERROR: {exc}")
        else:
            print(f"ERROR: {type(exc).__name__}. Inspect the local inputs and SQL configuration.")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
