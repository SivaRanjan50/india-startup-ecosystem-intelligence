import sys
import importlib
from pathlib import Path
from time import perf_counter
# from IPython.display import display
def display(df):
    print(df.to_string(index=False))

# Add dashboard directory to Python path
dashboard_path = Path(
    r"D:\Startup_Ecosystem_Analytics\dashboard"
)

sys.path.insert(0, str(dashboard_path))

import data

# Reload latest data.py
importlib.reload(data)

# Clear existing cache
data.clear_dashboard_cache()

print("=" * 65)
print("GROWTH & TRENDS - INTEGRATION VALIDATION")
print("=" * 65)

print("\nLoaded file:", data.__file__)

# Test uncached execution
start = perf_counter()

result = data.get_growth_trends_data()

uncached_time = perf_counter() - start

# Display returned datasets
print("\n1. DATASET STRUCTURE")
print("-" * 65)

for name, df in result.items():
    print(f"{name:20} : {df.shape}")

print("\n2. EXECUTIVE SUMMARY")
display(result["summary"])

print("\n3. YEARLY GROWTH TRENDS")
display(result["yearly"])

print("\n4. CAGR ANALYSIS")
display(result["cagr"])

print("\n5. STATE GROWTH ANALYSIS")
display(result["states"].head(10))

print("\n6. INDUSTRY GROWTH ANALYSIS")
display(result["industries"].head(10))

print("\n7. STATE-INDUSTRY COHORT ANALYSIS")
display(result["cohorts"].head(10))

# Test cached execution
start = perf_counter()

cached_result = data.get_growth_trends_data()

cached_time = perf_counter() - start

print("\n8. PERFORMANCE VALIDATION")
print("-" * 65)

print(f"Uncached execution: {uncached_time:.6f} seconds")
print(f"Cached execution:   {cached_time:.6f} seconds")

if cached_time > 0:
    print(f"Speed improvement: {uncached_time / cached_time:.2f}x")

# Business validation
summary = result["summary"].iloc[0]
yearly = result["yearly"]
cagr = result["cagr"]

checks = {
    "Total records": summary["total_startups"] == 250033,

    "Approved records": summary["approved_startups"] == 232855,

    "Cancelled records": summary["cancelled_startups"] == 2914,

    "Expired records": summary["expired_startups"] == 14264,

    "Financial years": len(yearly) == 11,

    "Latest completed FY":
        summary["comparison_financial_year"] == "2025-26",

    "Latest completed FY volume":
        summary["latest_completed_year_volume"] == 55255,

    "Absolute growth":
        summary["absolute_growth"] == 18815,

    "YoY growth":
        round(summary["yoy_growth_percentage"], 2) == 51.63,

    "Long-term CAGR":
        round(
            cagr.loc[
                cagr["growth_period"] == "LONG_TERM",
                "cagr_percentage"
            ].iloc[0], 2
        ) == 61.48,

    "Partial FY growth excluded":
        yearly.loc[
            yearly["recognition_financial_year"] == "2026-27",
            "yoy_growth_percentage"
        ].isna().all(),

    "State growth reconciliation":
        result["states"]["absolute_growth"].sum() == 18815,

    "Industry growth reconciliation":
        result["industries"]["absolute_growth"].sum() == 18815,

    "Cohort growth reconciliation":
        result["cohorts"]["absolute_growth"].sum() == 18815,

    "Cache consistency":
        all(
            result[key].equals(cached_result[key])
            for key in result
        )
}

print("\n9. FINAL VALIDATION RESULTS")
print("-" * 65)

for name, passed in checks.items():
    print(f"{name:35}: {'PASS' if passed else 'FAIL'}")

print("-" * 65)
print(f"Passed: {sum(checks.values())}/{len(checks)}")

print(
    "Overall validation:",
    "PASS" if all(checks.values()) else "FAIL"
)