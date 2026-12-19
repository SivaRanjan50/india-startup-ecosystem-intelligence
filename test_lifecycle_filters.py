
from time import perf_counter

from dashboard.data import (
    get_lifecycle_data,
    clear_dashboard_cache,
    load_data,
    build_filter_conditions
)

clear_dashboard_cache()

print("=" * 80)
print("LIFECYCLE - DYNAMIC FILTER VALIDATION")
print("=" * 80)

scenarios = [
    ("National overview", {}),

    ("Financial year", {
        "financial_year": "2024-25"
    }),

    ("State", {
        "state": "Maharashtra"
    }),

    ("Industry", {
        "industry": "IT Services"
    }),

    ("Recognition status", {
        "status": "APPROVE"
    }),

    ("Combined filters", {
        "financial_year": "2024-25",
        "state": "Maharashtra",
        "industry": "IT Services"
    }),

    ("Combined with status", {
        "financial_year": "2024-25",
        "state": "Maharashtra",
        "industry": "IT Services",
        "status": "APPROVE"
    }),

    ("Low-volume cohort", {
        "financial_year": "2024-25",
        "state": "Ladakh"
    }),

    ("Empty-result scenario", {
        "financial_year": "2016-17",
        "state": "Chandigarh",
        "status": "APPROVE"
    }),

    ("Repeated combined filters", {
        "financial_year": "2024-25",
        "state": "Maharashtra",
        "industry": "IT Services"
    })
]

components = [
    "ages",
    "stages",
    "age_stage",
    "incorporation_timing",
    "recognition_timing"
]

count_columns = [
    "total_startups",
    "approved_startups",
    "cancelled_startups",
    "expired_startups"
]

rate_columns = [
    "approval_percentage",
    "cancellation_percentage",
    "expiry_percentage",
    "non_approval_percentage"
]

results = []

for number, (name, filters) in enumerate(scenarios, 1):

    print(f"\n{number}. {name}")
    print("-" * 80)
    print("Filters:", filters)

    start = perf_counter()

    data = get_lifecycle_data(filters)

    elapsed = perf_counter() - start

    summary = data["summary"].iloc[0]

    total = int(summary["total_startups"])

    # Independent Silver-layer validation

    where_clause, params = build_filter_conditions(filters)

    query = f"""
        SELECT
            COUNT_BIG(*) AS total_startups,

            COALESCE(SUM(CASE
                WHEN recognition_status = 'APPROVE'
                THEN 1 ELSE 0 END), 0)
                AS approved_startups,

            COALESCE(SUM(CASE
                WHEN recognition_status = 'CANCELLED'
                THEN 1 ELSE 0 END), 0)
                AS cancelled_startups,

            COALESCE(SUM(CASE
                WHEN recognition_status = 'EXPIRED'
                THEN 1 ELSE 0 END), 0)
                AS expired_startups

        FROM silver.startups_feature_engineered

        {where_clause}
    """

    expected = load_data(query, params).iloc[0]

    checks = {}

    # Summary reconciliation

    checks["Silver count reconciliation"] = all(
        int(summary[column]) == int(expected[column])
        for column in count_columns
    )

    # Component reconciliation

    for key in components:

        frame = data[key]

        checks[f"{key} reconciliation"] = all(
            int(frame[column].sum())
            == int(expected[column])
            for column in count_columns
        )

        checks[f"{key} status reconciliation"] = (
            frame["approved_startups"]
            + frame["cancelled_startups"]
            + frame["expired_startups"]
            == frame["total_startups"]
        ).all()

    # Recognition status handling

    status_selected = filters.get("status") not in (
        None, "", "__ALL__"
    )

    if status_selected:

        checks["Summary rates unavailable"] = (
            summary[rate_columns].isna().all()
        )

        for key in components:

            checks[f"{key} rates unavailable"] = (
                data[key][rate_columns].isna().all().all()
            )

    elif total > 0:

        expected_approval = round(
            int(expected["approved_startups"])
            / total * 100,
            2
        )

        checks["Weighted summary approval"] = (
            abs(
                float(summary["approval_percentage"])
                - expected_approval
            ) <= 0.01
        )

        for key in components:

            frame = data[key]

            percentage_total = (
                frame["approval_percentage"]
                + frame["cancellation_percentage"]
                + frame["expiry_percentage"]
            )

            checks[f"{key} percentage validation"] = (
                (percentage_total - 100).abs() <= 0.02
            ).all()

    # Empty-result handling

    if total == 0:

        checks["Empty component validation"] = all(
            data[key].empty
            for key in components
        )

        checks["Empty cohort rates unavailable"] = (
            summary[rate_columns].isna().all()
        )

    passed = all(checks.values())

    results.append({
        "scenario": name,
        "records": total,
        "seconds": elapsed,
        "passed": passed
    })

    print("Lifecycle records :", total)
    print("Silver records    :", int(expected["total_startups"]))
    print("Age categories    :", len(data["ages"]))
    print("Stage categories  :", len(data["stages"]))
    print("Age-stage groups  :", len(data["age_stage"]))
    print("Approval rate     :", summary["approval_percentage"])
    print(f"Retrieval time    : {elapsed:.6f} seconds")

    for check, valid in checks.items():

        print(
            f"{check:40s}: "
            f"{'PASS' if valid else 'FAIL'}"
        )

    print("Scenario result   :", "PASS" if passed else "FAIL")


print("\n" + "=" * 80)
print("FINAL FILTER VALIDATION SUMMARY")
print("=" * 80)

for result in results:

    print(
        f"{result['scenario']:28s}"
        f" | Records: {result['records']:>7,}"
        f" | Time: {result['seconds']:.6f}s"
        f" | {'PASS' if result['passed'] else 'FAIL'}"
    )

passed_count = sum(
    bool(result["passed"])
    for result in results
)

print("\nTotal scenarios :", len(results))
print("Passed          :", passed_count)
print("Failed          :", len(results) - passed_count)

print(
    "Overall         :",
    "PASS" if passed_count == len(results) else "FAIL"
)

print("=" * 80)
