
import sys
from pathlib import Path
from time import perf_counter

sys.path.insert(
    0,
    str(Path(__file__).resolve().parent / "dashboard")
)

from data import (
    get_industry_sector_data,
    clear_dashboard_cache,
    warm_up_connection,
    get_cache_statistics
)

print("=" * 65)
print("INDUSTRY & SECTOR DATA LAYER VALIDATION")
print("=" * 65)

clear_dashboard_cache()
warm_up_connection()

start = perf_counter()

data = get_industry_sector_data()

elapsed = perf_counter() - start

print("\n1. KPI SUMMARY")
print(data["summary"].to_string(index=False))

print("\n2. TOP 10 INDUSTRIES")
print(data["industries"].head(10).to_string(index=False))

print("\n3. TOP 10 SECTORS")
print(data["sectors"].head(10).to_string(index=False))

print("\n4. INDUSTRY-SECTOR COMBINATIONS")
print(data["industry_sector"].head(10).to_string(index=False))

print("\n5. NATIONAL BENCHMARK")
print(data["benchmark"].to_string(index=False))

print("\n6. SECTOR NON-APPROVAL ANALYSIS")
print(
    data["sector_non_approval"]
    .head(10)
    .to_string(index=False)
)

print("\n7. DATASET DIMENSIONS")

for key, value in data.items():
    print(f"{key}: {value.shape}")

print("\n8. VALIDATION RESULTS")

summary = data["summary"].iloc[0]

checks = {
    "Total records":
        summary["total_startups"] == 250033,

    "Approved records":
        summary["approved_startups"] == 232855,

    "Cancelled records":
        summary["cancelled_startups"] == 2914,

    "Expired records":
        summary["expired_startups"] == 14264,

    "Industry count":
        len(data["industries"]) == 56,

    "Sector category count":
        len(data["sectors"]) == 227,

    "Industry-sector combinations":
        len(data["industry_sector"]) == 306,

    "Industry record reconciliation":
        data["industries"]["total_startups"].sum() == 250033,

    "Sector record reconciliation":
        data["sectors"]["total_startups"].sum() == 250033,

    "National approval percentage":
        round(float(
            data["benchmark"].iloc[0][
                "national_approval_percentage"
            ]
        ), 2) == 93.13
}

for name, passed in checks.items():
    print(f"{name}: {'PASS' if passed else 'FAIL'}")

print("\n9. PERFORMANCE")

print(f"Uncached retrieval: {elapsed:.6f} seconds")

start = perf_counter()

get_industry_sector_data()

cached_elapsed = perf_counter() - start

print(
    f"Cached retrieval: "
    f"{cached_elapsed:.6f} seconds"
)

print("\n10. CACHE STATISTICS")
print(get_cache_statistics())

print("\n" + "=" * 65)
print("OVERALL VALIDATION:", all(checks.values()))
print("=" * 65)
