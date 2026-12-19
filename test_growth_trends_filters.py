import sys
from pathlib import Path
from time import perf_counter

import pandas as pd

dashboard_path = Path(__file__).resolve().parent / "dashboard"

sys.path.insert(0, str(dashboard_path))

from data import (
    get_growth_trends_data,
    clear_dashboard_cache,
    load_data
)

clear_dashboard_cache()

# --------------------------------------------------
# TEST SCENARIOS
# --------------------------------------------------

scenarios = [
    ("National baseline", {}),

    ("Financial year", {
        "financial_year": "2024-25"
    }),

    ("Partial financial year", {
        "financial_year": "2026-27"
    }),

    ("State filter", {
        "state": "Maharashtra"
    }),

    ("Industry filter", {
        "industry": "IT Services"
    }),

    ("Status filter", {
        "status": "APPROVE"
    }),

    ("Combined filters", {
        "financial_year": "2024-25",
        "state": "Maharashtra",
        "industry": "IT Services"
    }),

    ("All four filters", {
        "financial_year": "2024-25",
        "state": "Maharashtra",
        "industry": "IT Services",
        "status": "APPROVE"
    }),

    ("First financial year", {
        "financial_year": "2016-17"
    }),

    ("Empty historical cohort", {
        "financial_year": "2016-17",
        "state": "Chandigarh",
        "status": "APPROVE"
    })
]

# --------------------------------------------------
# INDEPENDENT SILVER VALIDATION
# --------------------------------------------------

def get_expected_yearly(filters):

    conditions = []
    params = []

    column_mapping = {
        "state": "state",
        "industry": "industry",
        "status": "recognition_status"
    }

    for key, column in column_mapping.items():

        value = filters.get(key)

        if value not in (None, "", "__ALL__"):
            conditions.append(f"{column} = ?")
            params.append(value)

    financial_year = filters.get("financial_year")

    # Financial year is a historical cutoff.
    # Earlier years must remain available for YoY.
    if financial_year not in (None, "", "__ALL__"):

        conditions.append(
            "recognition_financial_year <= ?"
        )

        params.append(financial_year)

    where_clause = (
        "WHERE " + " AND ".join(conditions)
        if conditions else ""
    )

    query = f"""
        SELECT
            recognition_financial_year,
            COUNT_BIG(*) AS total_startups

        FROM silver.startups_feature_engineered

        {where_clause}

        GROUP BY recognition_financial_year

        ORDER BY recognition_financial_year
    """

    return load_data(query, params)


# --------------------------------------------------
# EXECUTE VALIDATION
# --------------------------------------------------

print("=" * 75)
print("GROWTH & TRENDS - DYNAMIC FILTER VALIDATION")
print("=" * 75)

test_results = []

for test_name, filters in scenarios:

    print(f"\nTEST: {test_name}")
    print("-" * 75)
    print("Filters:", filters)

    try:

        start = perf_counter()

        result = get_growth_trends_data(filters)

        elapsed = perf_counter() - start

        summary = result["summary"].iloc[0]
        yearly = result["yearly"]

        expected = get_expected_yearly(filters)

        # Compare annual volumes against Silver.
        # Missing years are treated as zero.

        actual_counts = (
            yearly.groupby("recognition_financial_year")
            ["total_startups"].sum()
        )

        expected_counts = (
            expected.groupby("recognition_financial_year")
            ["total_startups"].sum()
        )

        actual_counts, expected_counts = (
            actual_counts.align(
                expected_counts,
                fill_value=0
            )
        )

        yearly_match = (
            actual_counts == expected_counts
        ).all()

        status_match = (
            yearly["total_startups"]
            ==
            yearly["approved_startups"]
            + yearly["cancelled_startups"]
            + yearly["expired_startups"]
        ).all()

        partial = yearly[
            yearly["recognition_financial_year"]
            == "2026-27"
        ]

        partial_valid = (
            partial["yoy_growth_percentage"]
            .isna()
            .all()
        )

        cagr_valid = (
            result["cagr"].empty
            or (
                result["cagr"]["ending_financial_year"]
                != "2026-27"
            ).all()
        )

        checks = {
            "Yearly Silver reconciliation": yearly_match,
            "Status count reconciliation": status_match,
            "Partial-year growth excluded": partial_valid,
            "Partial-year CAGR excluded": cagr_valid
        }

        growth = summary["absolute_growth"]

        if pd.notna(growth):

            for key in ["states", "industries", "cohorts"]:

                checks[f"{key} growth reconciliation"] = (
                    abs(
                        result[key]["absolute_growth"].sum()
                        - growth
                    ) < 0.000001
                )

        if filters.get("status") == "APPROVE":

            checks["Approved status isolation"] = (
                yearly["cancelled_startups"].sum() == 0
                and yearly["expired_startups"].sum() == 0
            )

        if filters.get("financial_year") == "2016-17":

            checks["First-year YoY unavailable"] = (
                pd.isna(summary["yoy_growth_percentage"])
            )

        if filters.get("financial_year") == "2026-27":

            checks["Latest completed comparison year"] = (
                summary["comparison_financial_year"]
                == "2025-26"
            )

        if expected.empty:

            checks["Empty cohort handling"] = (
                yearly["total_startups"].sum() == 0
            )

        print(
            "Historical records:",
            f"{yearly['total_startups'].sum():,}"
        )

        print(
            "Comparison FY:",
            summary["comparison_financial_year"]
        )

        print(
            "YoY growth:",
            summary["yoy_growth_percentage"]
        )

        print(f"Execution time: {elapsed:.6f} seconds")

        for name, passed in checks.items():

            print(
                f"{name:40}: "
                f"{'PASS' if passed else 'FAIL'}"
            )

        passed = all(checks.values())

        test_results.append({
            "test": test_name,
            "passed": passed,
            "execution_time": elapsed
        })

    except Exception as error:

        print("ERROR:", error)

        test_results.append({
            "test": test_name,
            "passed": False,
            "execution_time": None
        })


# --------------------------------------------------
# CACHE CONSISTENCY
# --------------------------------------------------

print("\n" + "=" * 75)
print("CACHE CONSISTENCY TEST")
print("=" * 75)

filters = {
    "financial_year": "2024-25",
    "state": "Maharashtra",
    "industry": "IT Services"
}

first = get_growth_trends_data(filters)

start = perf_counter()

second = get_growth_trends_data(filters)

cached_time = perf_counter() - start

cache_passed = all(
    first[key].equals(second[key])
    for key in first
)

print(f"Cached execution: {cached_time:.6f} seconds")

print(
    "Cache consistency:",
    "PASS" if cache_passed else "FAIL"
)

test_results.append({
    "test": "Repeated cached execution",
    "passed": cache_passed,
    "execution_time": cached_time
})


# --------------------------------------------------
# FINAL RESULTS
# --------------------------------------------------

results_df = pd.DataFrame(test_results)

print("\n" + "=" * 75)
print("FINAL DYNAMIC FILTER VALIDATION")
print("=" * 75)

print(results_df.to_string(index=False))

passed_count = int(results_df["passed"].sum())

print(
    f"\nPassed: {passed_count}/{len(results_df)}"
)

print(
    "Overall validation:",
    "PASS" if results_df["passed"].all() else "FAIL"
)