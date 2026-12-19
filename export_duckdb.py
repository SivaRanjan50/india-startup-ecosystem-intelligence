import sys
from pathlib import Path
from time import perf_counter

import duckdb
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(PROJECT_ROOT / "dashboard"))

from data import engine

# Keep the database outside the public Git repository.
OUTPUT_DIR = PROJECT_ROOT.parent / "Startup_DuckDB_Deployment"
OUTPUT_FILE = OUTPUT_DIR / "startup_demo.duckdb"

OBJECTS = [
    "vw_startup_ecosystem_overview",
    "vw_state_startup_analysis",
    "vw_industry_startup_analysis",
    "vw_yearly_startup_trends",
    "dim_financial_year",
    "dim_state",
    "dim_industry",
    "agg_geography_state",
    "agg_geography_top_cities",
    "agg_national_benchmark",
    "agg_geography_state_dynamic",
    "agg_geography_city_dynamic",
    "agg_industry_sector_dynamic",
    "agg_lifecycle_static",
    "agg_lifecycle_dynamic"
]

RECONCILIATION_OBJECTS = [
    "vw_startup_ecosystem_overview",
    "vw_state_startup_analysis",
    "vw_industry_startup_analysis",
    "vw_yearly_startup_trends",
    "agg_geography_state",
    "agg_geography_state_dynamic",
    "agg_geography_city_dynamic",
    "agg_industry_sector_dynamic",
    "agg_lifecycle_static",
    "agg_lifecycle_dynamic"
]


def export_database():

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    if OUTPUT_FILE.exists():
        raise FileExistsError(
            f"Output already exists: {OUTPUT_FILE}"
        )

    start = perf_counter()
    total_rows = 0

    print("=" * 75)
    print("SQL SERVER TO DUCKDB - GOLD EXPORT")
    print("=" * 75)

    db = duckdb.connect(str(OUTPUT_FILE))

    try:
        db.execute("BEGIN TRANSACTION")
        db.execute("CREATE SCHEMA gold")

        with engine.connect() as source:
            expected_city_total = source.exec_driver_sql("""
                SELECT COUNT_BIG(*)
                FROM silver.startups_feature_engineered
                WHERE city IS NOT NULL
                    AND LTRIM(RTRIM(city)) <> ''
                    AND LEN(LTRIM(RTRIM(city))) <= 100
                    AND city_quality_flag = 'NOT_FLAGGED'
            """).scalar()
            for name in OBJECTS:

                frame = pd.read_sql_query(
                    f"SELECT * FROM gold.[{name}]",
                    source,
                    coerce_float=False
                )

                if "entity_name" in frame.columns.str.lower():
                    raise ValueError(
                        f"Individual-level identifier found: {name}"
                    )

                db.register("export_frame", frame)

                try:
                    db.execute(
                        f'CREATE TABLE gold."{name}" AS '
                        "SELECT * FROM export_frame"
                    )
                finally:
                    db.unregister("export_frame")

                target_count = db.execute(
                    f'SELECT COUNT(*) FROM gold."{name}"'
                ).fetchall()[0][0]

                if target_count != len(frame):
                    raise ValueError(
                        f"Row count mismatch: {name}"
                    )

                total_rows += target_count

                print(
                    f"{name:<42} "
                    f"{target_count:>9,} rows | PASSED"
                )

        print("\nDATA RECONCILIATION")
        print("-" * 75)

        expected_total = 250033

        for name in RECONCILIATION_OBJECTS:

            actual = db.execute(
                f'SELECT SUM(total_startups) FROM gold."{name}"'
            ).fetchall()[0][0]

            expected = (
                expected_city_total
                if name == "agg_geography_city_dynamic"
                else expected_total
            )

            if actual != expected:
                raise ValueError(
                    f"Reconciliation failed: {name}: "
                    f"Expected {expected:,}, actual {actual:,}"
                )

            print(f"{name:<42} {actual:>9,} | PASSED")

        expected_status = {
            "APPROVE": 232855,
            "CANCELLED": 2914,
            "EXPIRED": 14264
        }

        actual_status = dict(
            db.execute("""
                SELECT recognition_status,
                       SUM(total_startups)
                FROM gold.agg_geography_state_dynamic
                GROUP BY recognition_status
            """).fetchall()
        )

        if actual_status != expected_status:
            raise ValueError(
                "Recognition status reconciliation failed."
            )

        print("Recognition status reconciliation: PASSED")

        db.execute("COMMIT")

    except Exception:
        db.execute("ROLLBACK")
        raise

    finally:
        db.close()
        engine.dispose()

    print("\n" + "=" * 75)
    print(f"Objects exported: {len(OBJECTS)}/15")
    print(f"Total physical rows: {total_rows:,}")
    print(f"Database size: {OUTPUT_FILE.stat().st_size / 1024**2:.2f} MB")
    print(f"Execution time: {perf_counter() - start:.3f} seconds")
    print(f"Database location: {OUTPUT_FILE}")
    print("DUCKDB EXPORT COMPLETED SUCCESSFULLY")
    print("=" * 75)


if __name__ == "__main__":
    export_database()