import sys
import argparse
import logging

from pathlib import Path
from time import perf_counter
from sqlalchemy import text


# =========================================================
# 1. IMPORT EXISTING DATABASE ENGINE
# =========================================================

sys.path.insert(
    0,
    str(Path(__file__).resolve().parent / "dashboard")
)

from data import engine


# =========================================================
# 2. LOGGING CONFIGURATION
# =========================================================

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S"
)

logger = logging.getLogger("gold_refresh")


# =========================================================
# 3. GOLD REFRESH CONFIGURATION
# =========================================================

REFRESH_PROCEDURES = [
    (
        "Dimension Refresh",
        "gold.usp_refresh_dimensions"
    ),
    (
        "Geography Refresh",
        "gold.usp_refresh_geography_serving"
    ),
    (
        "Industry and Sector Refresh",
        "gold.usp_refresh_industry_sector_serving"
    ),
    (
        "Lifecycle Refresh",
        "gold.usp_refresh_lifecycle_serving"
    )
]

DIMENSIONS = {
    "Financial Year": (
        "gold.dim_financial_year",
        "recognition_financial_year"
    ),
    "State": (
        "gold.dim_state",
        "state"
    ),
    "Industry": (
        "gold.dim_industry",
        "industry"
    )
}

AGGREGATION_TABLES = [
    "gold.agg_geography_state_dynamic",
    "gold.agg_geography_city_dynamic",
    "gold.agg_geography_state",
    "gold.agg_geography_top_cities",
    "gold.agg_national_benchmark",
    "gold.agg_industry_sector_dynamic",
    "gold.agg_lifecycle_dynamic",
    "gold.agg_lifecycle_static"
]


# =========================================================
# 4. SQL EXECUTION HELPERS
# =========================================================

def fetch_one(connection, query):

    with connection.execute(text(query)) as result:

        return dict(result.mappings().one())


def fetch_all(connection, query):

    with connection.execute(text(query)) as result:

        return [
            dict(row)
            for row in result.mappings().all()
        ]


def fetch_scalar(connection, query):

    with connection.execute(text(query)) as result:

        return result.scalar_one()


# =========================================================
# 5. TRANSACTION VALIDATION
# =========================================================

def validate_transaction(connection):

    result = fetch_one(
        connection,
        """
        SELECT
            @@TRANCOUNT AS transaction_count,
            XACT_STATE() AS transaction_state
        """
    )

    if (
        result["transaction_count"] != 1
        or result["transaction_state"] != 1
    ):

        raise RuntimeError(
            f"Unexpected transaction state: {result}"
        )


# =========================================================
# 6. STORED PROCEDURE EXECUTION
# =========================================================

def execute_procedure(
    connection,
    procedure_name
):

    start = perf_counter()

    # Consume all result sets returned by SQL Server.
    # The raw cursor uses the same database transaction.

    cursor = (
        connection.connection
        .driver_connection
        .cursor()
    )

    try:

        cursor.execute(
            f"EXEC {procedure_name}"
        )

        while True:

            if cursor.description is not None:

                columns = [
                    column[0]
                    for column in cursor.description
                ]

                for row in cursor.fetchall():

                    summary = dict(
                        zip(columns, row)
                    )

                    logger.info(
                        "Procedure summary: %s",
                        summary
                    )

            if not cursor.nextset():
                break

    finally:

        cursor.close()

    validate_transaction(connection)

    return perf_counter() - start


# =========================================================
# 7. SILVER SOURCE VALIDATION
# =========================================================

def validate_silver_source(connection):

    source = fetch_one(
        connection,
        """
        SELECT
            COUNT_BIG(*) AS total_records,

            COUNT_BIG(
                CASE
                    WHEN recognition_status = 'APPROVE'
                    THEN 1
                END
            ) AS approved,

            COUNT_BIG(
                CASE
                    WHEN recognition_status = 'CANCELLED'
                    THEN 1
                END
            ) AS cancelled,

            COUNT_BIG(
                CASE
                    WHEN recognition_status = 'EXPIRED'
                    THEN 1
                END
            ) AS expired

        FROM silver.startups_feature_engineered
        """
    )

    if source["total_records"] == 0:

        raise ValueError(
            "Silver source is empty."
        )

    status_total = (
        source["approved"]
        + source["cancelled"]
        + source["expired"]
    )

    if status_total != source["total_records"]:

        raise ValueError(
            "Silver recognition status reconciliation failed."
        )

    logger.info(
        "Silver source records: %s",
        f"{source['total_records']:,}"
    )

    return source


# =========================================================
# 8. DIMENSION VALIDATION
# =========================================================

def validate_dimensions(connection):

    checks = {}

    for name, configuration in DIMENSIONS.items():

        table_name, column_name = configuration

        result = fetch_one(
            connection,
            f"""
            SELECT

                (
                    SELECT COUNT_BIG(*)
                    FROM {table_name}
                ) AS total_records,

                (
                    SELECT COUNT(DISTINCT {column_name})
                    FROM {table_name}
                ) AS distinct_records,

                (
                    SELECT COUNT_BIG(*)
                    FROM {table_name}
                    WHERE {column_name} IS NULL
                ) AS null_records,

                (
                    SELECT COUNT_BIG(*)
                    FROM (
                        SELECT {column_name}
                        FROM silver.startups_feature_engineered
                        WHERE {column_name} IS NOT NULL

                        EXCEPT

                        SELECT {column_name}
                        FROM {table_name}
                    ) AS missing
                ) AS missing_records,

                (
                    SELECT COUNT_BIG(*)
                    FROM (
                        SELECT {column_name}
                        FROM {table_name}

                        EXCEPT

                        SELECT {column_name}
                        FROM silver.startups_feature_engineered
                        WHERE {column_name} IS NOT NULL
                    ) AS unexpected
                ) AS unexpected_records
            """
        )

        checks[f"{name} dimension"] = (

            result["total_records"] > 0

            and result["total_records"]
            == result["distinct_records"]

            and result["null_records"] == 0

            and result["missing_records"] == 0

            and result["unexpected_records"] == 0
        )

        logger.info(
            "%s dimension: %s records",
            name,
            result["total_records"]
        )

    return checks


# =========================================================
# 9. GOLD AGGREGATION VALIDATION
# =========================================================

def validate_aggregations(
    connection,
    source
):

    checks = {}

    silver_total = source["total_records"]

    full_coverage_tables = [
        "gold.agg_geography_state_dynamic",
        "gold.agg_geography_state",
        "gold.agg_industry_sector_dynamic",
        "gold.agg_lifecycle_dynamic",
        "gold.agg_lifecycle_static"
    ]

    for table_name in full_coverage_tables:

        total = fetch_scalar(
            connection,
            f"""
            SELECT
                COALESCE(
                    SUM(CAST(total_startups AS BIGINT)),
                    0
                )
            FROM {table_name}
            """
        )

        checks[f"{table_name} reconciliation"] = (
            total == silver_total
        )

    # -----------------------------------------------------
    # Dynamic city reconciliation
    # -----------------------------------------------------

    qualifying_city_records = fetch_scalar(
        connection,
        """
        SELECT COUNT_BIG(*)
        FROM silver.startups_feature_engineered
        WHERE city IS NOT NULL
          AND LTRIM(RTRIM(city)) <> ''
          AND LEN(LTRIM(RTRIM(city))) <= 100
          AND city_quality_flag = 'NOT_FLAGGED'
        """
    )

    dynamic_city_total = fetch_scalar(
        connection,
        """
        SELECT COALESCE(SUM(total_startups), 0)
        FROM gold.agg_geography_city_dynamic
        """
    )

    checks["Dynamic city reconciliation"] = (
        qualifying_city_records == dynamic_city_total
    )

    # -----------------------------------------------------
    # Top 20 city full-value reconciliation
    # -----------------------------------------------------

    city_mismatches = fetch_scalar(
        connection,
        """
        WITH expected AS (
            SELECT TOP (20)
                state,
                city,
                SUM(total_startups) AS total_startups,

                SUM(
                    CASE
                        WHEN recognition_status = 'APPROVE'
                        THEN total_startups
                        ELSE 0
                    END
                ) AS approved_startups,

                CAST(
                    100.0 * SUM(
                        CASE
                            WHEN recognition_status = 'APPROVE'
                            THEN total_startups
                            ELSE 0
                        END
                    )
                    / NULLIF(SUM(total_startups), 0)
                    AS DECIMAL(5,2)
                ) AS approval_percentage

            FROM gold.agg_geography_city_dynamic
            GROUP BY state, city
            ORDER BY
                SUM(total_startups) DESC,
                state,
                city
        ),
        missing AS (
            SELECT * FROM expected

            EXCEPT

            SELECT
                state,
                city,
                total_startups,
                approved_startups,
                approval_percentage
            FROM gold.agg_geography_top_cities
        ),
        unexpected AS (
            SELECT
                state,
                city,
                total_startups,
                approved_startups,
                approval_percentage
            FROM gold.agg_geography_top_cities

            EXCEPT

            SELECT * FROM expected
        )
        SELECT
            (SELECT COUNT_BIG(*) FROM missing)
            +
            (SELECT COUNT_BIG(*) FROM unexpected)
        """
    )

    checks["Top city value reconciliation"] = (
        city_mismatches == 0
    )

    # -----------------------------------------------------
    # Recognition status reconciliation
    # -----------------------------------------------------

    for table_name in [
        "gold.agg_geography_state",
        "gold.agg_lifecycle_static"
    ]:

        status = fetch_one(
            connection,
            f"""
            SELECT
                SUM(CAST(approved_startups AS BIGINT))
                    AS approved,

                SUM(CAST(cancelled_startups AS BIGINT))
                    AS cancelled,

                SUM(CAST(expired_startups AS BIGINT))
                    AS expired

            FROM {table_name}
            """
        )

        checks[f"{table_name} status reconciliation"] = (

            status["approved"] == source["approved"]

            and status["cancelled"] == source["cancelled"]

            and status["expired"] == source["expired"]
        )

    # -----------------------------------------------------
    # National benchmark validation
    # -----------------------------------------------------

    benchmark = fetch_one(
        connection,
        """
        SELECT
            national_total,
            national_approved,
            national_approval_percentage
        FROM gold.agg_national_benchmark
        """
    )

    expected_percentage = (
        100 * source["approved"] / silver_total
    )

    checks["National benchmark total"] = (
        benchmark["national_total"] == silver_total
    )

    checks["National benchmark approved"] = (
        benchmark["national_approved"]
        == source["approved"]
    )

    checks["National benchmark percentage"] = (

        benchmark["national_approval_percentage"]
        is not None

        and abs(
            float(
                benchmark["national_approval_percentage"]
            )
            - expected_percentage
        ) <= 0.0051
    )

    return checks


# =========================================================
# 10. GOLD TABLE INVENTORY
# =========================================================

def print_gold_inventory(connection):

    logger.info("=" * 75)
    logger.info("GOLD TABLE INVENTORY")
    logger.info("=" * 75)

    tables = [
        configuration[0]
        for configuration in DIMENSIONS.values()
    ] + AGGREGATION_TABLES

    for table_name in tables:

        row_count = fetch_scalar(
            connection,
            f"""
            SELECT COUNT_BIG(*)
            FROM {table_name}
            """
        )

        logger.info(
            "%-42s %12s",
            table_name,
            f"{row_count:,}"
        )


# =========================================================
# 11. COMPLETE GOLD REFRESH ORCHESTRATION
# =========================================================

def refresh_gold(dry_run=True):

    start = perf_counter()

    timings = {}
    checks = {}

    logger.info("=" * 75)
    logger.info("INDIA STARTUP ECOSYSTEM - GOLD REFRESH")
    logger.info("=" * 75)

    logger.info(
        "Execution mode: %s",
        "DRY RUN" if dry_run else "PERMANENT REFRESH"
    )

    try:

        with engine.connect() as connection:

            dbapi_connection = (
                connection.connection.driver_connection
            )

            if dbapi_connection.autocommit:

                raise RuntimeError(
                    "Autocommit must be disabled."
                )

            transaction = connection.begin()

            try:

                # Confirm database and establish
                # the outer SQL Server transaction.

                database_name = fetch_scalar(
                    connection,
                    "SELECT DB_NAME()"
                )

                logger.info(
                    "Connected database: %s",
                    database_name
                )

                validate_transaction(connection)

                # Validate Silver before refreshing Gold.

                source = validate_silver_source(
                    connection
                )

                # Execute all four procedures.

                for name, procedure in REFRESH_PROCEDURES:

                    logger.info("-" * 75)

                    logger.info(
                        "Starting: %s",
                        name
                    )

                    elapsed = execute_procedure(
                        connection,
                        procedure
                    )

                    timings[name] = elapsed

                    logger.info(
                        "%s completed in %.3f seconds",
                        name,
                        elapsed
                    )

                # Perform validation before commit.

                logger.info("=" * 75)
                logger.info("DATA QUALITY VALIDATION")
                logger.info("=" * 75)

                checks.update(
                    validate_dimensions(connection)
                )

                checks.update(
                    validate_aggregations(
                        connection,
                        source
                    )
                )

                for name, passed in checks.items():

                    logger.info(
                        "%-65s %s",
                        name,
                        "PASSED" if passed else "FAILED"
                    )

                failed_checks = [
                    name
                    for name, passed in checks.items()
                    if not passed
                ]

                if failed_checks:

                    raise ValueError(
                        "Data quality validation failed: "
                        + ", ".join(failed_checks)
                    )

                print_gold_inventory(connection)

                validate_transaction(connection)

                # Commit or rollback.

                if dry_run:

                    transaction.rollback()

                    logger.info(
                        "DRY RUN: All refresh changes rolled back."
                    )

                else:

                    transaction.commit()

                    logger.info(
                        "PERMANENT REFRESH: Transaction committed."
                    )

            except Exception:

                if transaction.is_active:

                    transaction.rollback()

                raise

        # -------------------------------------------------
        # Execution summary
        # -------------------------------------------------

        logger.info("=" * 75)
        logger.info("REFRESH PERFORMANCE SUMMARY")
        logger.info("=" * 75)

        for name, elapsed in timings.items():

            logger.info(
                "%-40s %.3f seconds",
                name,
                elapsed
            )

        logger.info(
            "Validation checks passed: %s/%s",
            sum(checks.values()),
            len(checks)
        )

        logger.info(
            "Total execution time: %.3f seconds",
            perf_counter() - start
        )

        logger.info(
            "GOLD REFRESH COMPLETED SUCCESSFULLY"
        )

        if not dry_run:

            logger.info(
                "Restart the Dash application to load "
                "the refreshed Gold data."
            )

        logger.info("=" * 75)

        return True

    except Exception:

        logger.exception(
            "GOLD REFRESH FAILED"
        )

        return False


# =========================================================
# 12. COMMAND LINE INTERFACE
# =========================================================

def main():

    parser = argparse.ArgumentParser(
        description=(
            "India Startup Ecosystem Gold refresh pipeline"
        )
    )

    mode = parser.add_mutually_exclusive_group()

    mode.add_argument(
        "--dry-run",
        action="store_true",
        help="Refresh, validate and roll back all changes."
    )

    mode.add_argument(
        "--commit",
        action="store_true",
        help="Refresh, validate and commit all changes."
    )

    args = parser.parse_args()

    try:

        success = refresh_gold(
            dry_run=not args.commit
        )

    finally:

        engine.dispose()

    return 0 if success else 1


# =========================================================
# 13. SCRIPT ENTRY POINT
# =========================================================

if __name__ == "__main__":

    sys.exit(main())