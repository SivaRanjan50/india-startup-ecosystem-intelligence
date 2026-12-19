
from time import perf_counter
from dashboard.data import (
    get_lifecycle_data,
    clear_dashboard_cache,
    get_cache_statistics
)

print("=" * 75)
print("STARTUP LIFECYCLE - DATA VALIDATION")
print("=" * 75)

clear_dashboard_cache()

# 1. Uncached data retrieval

start = perf_counter()

data = get_lifecycle_data()

uncached_time = perf_counter() - start

# 2. Cached data retrieval

start = perf_counter()

cached_data = get_lifecycle_data()

cached_time = perf_counter() - start

# 3. Data structure validation

print("\n1. DATA COMPONENTS")
print("-" * 75)

for name, frame in data.items():
    print(f"{name:25s}: {frame.shape}")

# 4. Summary

summary = data["summary"].iloc[0]

print("\n2. LIFECYCLE SUMMARY")
print("-" * 75)

for column, value in summary.items():
    print(f"{column:35s}: {value}")

# 5. Detailed analysis

components = [
    ("AGE DISTRIBUTION", "ages"),
    ("DEVELOPMENT STAGES", "stages"),
    ("AGE-STAGE RELATIONSHIP", "age_stage"),
    ("INCORPORATION TIMING", "incorporation_timing"),
    ("RECOGNITION TIMING", "recognition_timing")
]

for title, key in components:

    print(f"\n{title}")
    print("-" * 75)
    print(data[key].to_string(index=False))

# 6. Expected national totals

expected_counts = {
    "total_startups": 250033,
    "approved_startups": 232855,
    "cancelled_startups": 2914,
    "expired_startups": 14264
}

checks = {}

for column, expected in expected_counts.items():
    checks[f"Summary {column}"] = (
        int(summary[column]) == expected
    )

# 7. Category validation

expected_categories = {
    "ages": 6,
    "stages": 5,
    "age_stage": 28,
    "incorporation_timing": 3,
    "recognition_timing": 3
}

for key, expected in expected_categories.items():

    frame = data[key]

    checks[f"{key} category count"] = (
        len(frame) == expected
    )

    checks[f"{key} national reconciliation"] = all(
        int(frame[column].sum()) == expected_value
        for column, expected_value
        in expected_counts.items()
    )

    status_total = (
        frame["approved_startups"]
        + frame["cancelled_startups"]
        + frame["expired_startups"]
    )

    checks[f"{key} status reconciliation"] = (
        status_total == frame["total_startups"]
    ).all()

    percentage_total = (
        frame["approval_percentage"]
        + frame["cancellation_percentage"]
        + frame["expiry_percentage"]
    )

    checks[f"{key} percentage validation"] = (
        (percentage_total - 100).abs() <= 0.02
    ).all()

    expected_approval = (
        100 * frame["approved_startups"]
        / frame["total_startups"]
    ).round(2)

    checks[f"{key} weighted approval"] = (
        (frame["approval_percentage"]
         - expected_approval).abs() <= 0.01
    ).all()

# 8. Business metric validation

checks["National approval rate"] = (
    round(float(summary["approval_percentage"]), 2)
    == 93.13
)

checks["Leading age category"] = (
    summary["leading_age_category"] == "1_TO_3_YEARS"
)

checks["Leading age records"] = (
    int(summary["leading_age_count"]) == 113705
)

checks["Leading development stage"] = (
    summary["leading_stage"] == "Validation"
)

checks["Leading stage records"] = (
    int(summary["leading_stage_count"]) == 84669
)

checks["Early-stage records"] = (
    int(summary["early_stage_records"]) == 161871
)

checks["Scaling records"] = (
    int(summary["scaling_records"]) == 27453
)

checks["Missing stage records"] = (
    int(summary["missing_stage_records"]) == 1600
)

checks["Review-required records"] = (
    int(summary["review_required_records"]) == 52
)

checks["After financial year records"] = (
    int(summary["after_financial_year_records"]) == 52
)

checks["Cached data consistency"] = all(
    data[key].equals(cached_data[key])
    for key in data
)

# 9. Final validation results

print("\nFINAL VALIDATION RESULTS")
print("=" * 75)

for name, passed in checks.items():

    result = "PASS" if passed else "FAIL"

    print(f"{name:50s}: {result}")

passed_count = sum(bool(value) for value in checks.values())
failed_count = len(checks) - passed_count

print("\nTotal checks :", len(checks))
print("Passed       :", passed_count)
print("Failed       :", failed_count)

print(
    "Overall      :",
    "PASS" if all(checks.values()) else "FAIL"
)

# 10. Performance benchmarking

print("\nPERFORMANCE BENCHMARK")
print("=" * 75)

print(f"Uncached retrieval : {uncached_time:.6f} seconds")
print(f"Cached retrieval   : {cached_time:.6f} seconds")

if cached_time > 0:
    print(
        f"Cache speedup      : "
        f"{uncached_time / cached_time:.2f}x"
    )

if uncached_time > 0:
    reduction = (
        (uncached_time - cached_time)
        / uncached_time
    ) * 100

    print(f"Time reduction     : {reduction:.2f}%")

print("\nLIFECYCLE CACHE STATISTICS")
print("-" * 75)

print(get_cache_statistics()["lifecycle_data"])

print("\n" + "=" * 75)
print("LIFECYCLE VALIDATION COMPLETED")
print("=" * 75)
