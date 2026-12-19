
import sys
from pathlib import Path
from time import perf_counter

import pandas as pd

sys.path.insert(
    0,
    str(Path(__file__).resolve().parent / "dashboard")
)

from data import (
    get_industry_sector_data,
    clear_dashboard_cache,
    warm_up_connection,
    load_data,
    build_filter_conditions
)

print("=" * 75)
print("INDUSTRY & SECTOR - DYNAMIC FILTER VALIDATION")
print("=" * 75)

clear_dashboard_cache()
warm_up_connection()

test_cases = [
    ("National Overview", {}),

    ("Financial Year", {
        "financial_year": "2024-25"
    }),

    ("State Filter", {
        "state": "Maharashtra"
    }),

    ("Industry Filter", {
        "industry": "IT Services"
    }),

    ("Recognition Status", {
        "status": "APPROVE"
    }),

    ("Combined Filters", {
        "financial_year": "2024-25",
        "state": "Maharashtra",
        "industry": "IT Services"
    }),

    ("All Four Filters", {
        "financial_year": "2024-25",
        "state": "Maharashtra",
        "industry": "IT Services",
        "status": "APPROVE"
    }),

    ("Ladakh Filter", {
        "financial_year": "2024-25",
        "state": "Ladakh"
    }),

    ("Empty Result", {
        "financial_year": "2016-17",
        "state": "Chandigarh",
        "status": "APPROVE"
    }),

    ("Repeated Combined Filters", {
        "financial_year": "2024-25",
        "state": "Maharashtra",
        "industry": "IT Services"
    })
]

results = []

for test_name, filters in test_cases:

    print("\n" + "-" * 75)
    print("TEST:", test_name)
    print("Filters:", filters)

    # Measure dashboard data retrieval

    start = perf_counter()

    data = get_industry_sector_data(filters)

    elapsed = perf_counter() - start

    summary = data["summary"].iloc[0]

    actual_total = int(summary["total_startups"])

    # Independent Silver source validation

    where_clause, params = build_filter_conditions(
        filters
    )

    query = f"""
        SELECT
            COUNT_BIG(*) AS expected_total
        FROM silver.startups_feature_engineered
        {where_clause};
    """

    expected_total = int(
        load_data(query, params)
        .iloc[0]["expected_total"]
    )

    # Validate benchmark context

    benchmark_where, benchmark_params = (
        build_filter_conditions({
            "financial_year": filters.get(
                "financial_year"
            )
        })
    )

    benchmark_query = f"""
        SELECT
            COUNT_BIG(*) AS expected_total,

            COALESCE(SUM(
                CASE
                    WHEN recognition_status = 'APPROVE'
                    THEN CAST(1 AS BIGINT)
                    ELSE CAST(0 AS BIGINT)
                END
            ), 0) AS expected_approved

        FROM silver.startups_feature_engineered
        {benchmark_where};
    """

    expected_benchmark = load_data(
        benchmark_query,
        benchmark_params
    ).iloc[0]

    actual_benchmark = data["benchmark"].iloc[0]

    status_selected = filters.get("status") not in (
        None, "", "__ALL__"
    )

    checks = {
        "Source record count":
            actual_total == expected_total,

        "Industry reconciliation":
            data["industries"]["total_startups"].sum()
            == actual_total,

        "Sector reconciliation":
            data["sectors"]["total_startups"].sum()
            == actual_total,

        "Industry-sector reconciliation":
            data["industry_sector"]["total_startups"].sum()
            == actual_total,

        "Recognition status reconciliation":
            (
                summary["approved_startups"]
                + summary["cancelled_startups"]
                + summary["expired_startups"]
            ) == actual_total,

        "Benchmark total":
            actual_benchmark["national_total"]
            == expected_benchmark["expected_total"],

        "Benchmark approved":
            actual_benchmark["national_approved"]
            == expected_benchmark["expected_approved"],

        "Status filter detection":
            bool(summary["status_selected"])
            == status_selected
    }

    if status_selected or actual_total == 0:

        checks["Approval rate unavailable"] = (
            pd.isna(summary["approval_percentage"])
        )

        checks["Non-approval rate unavailable"] = (
            pd.isna(summary["non_approval_percentage"])
        )

    else:

        expected_approval = round(
            100 * summary["approved_startups"]
            / actual_total,
            2
        )

        checks["Weighted approval calculation"] = (
            abs(
                float(summary["approval_percentage"])
                - expected_approval
            ) < 0.011
        )

    if actual_total == 0:

        checks["Empty industry data"] = (
            data["industries"].empty
        )

        checks["Empty sector data"] = (
            data["sectors"].empty
        )

    if status_selected:

        checks["Non-approval ranking unavailable"] = (
            data["sector_non_approval"].empty
        )

    passed = all(checks.values())

    print("Expected records:", expected_total)
    print("Actual records:", actual_total)

    print(
        "Active industries:",
        summary["active_industries"]
    )

    print(
        "Active sectors:",
        summary["active_sectors"]
    )

    print(
        "National benchmark:",
        actual_benchmark["national_approval_percentage"]
    )

    print(f"Retrieval time: {elapsed:.6f} seconds")

    for name, valid in checks.items():

        print(
            f"{name}: "
            f"{'PASS' if valid else 'FAIL'}"
        )

    results.append({
        "test": test_name,
        "expected_records": expected_total,
        "actual_records": actual_total,
        "retrieval_seconds": round(elapsed, 6),
        "validation": "PASS" if passed else "FAIL"
    })


print("\n" + "=" * 75)
print("FINAL FILTER VALIDATION SUMMARY")
print("=" * 75)

results_df = pd.DataFrame(results)

print(results_df.to_string(index=False))

print(
    "\nPassed tests:",
    (results_df["validation"] == "PASS").sum(),
    "/",
    len(results_df)
)

print(
    "Overall validation:",
    results_df["validation"].eq("PASS").all()
)
