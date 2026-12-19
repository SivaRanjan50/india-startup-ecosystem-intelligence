
from time import perf_counter

from dashboard.data import (
    get_filter_options,
    get_filtered_dashboard_data
)

def measure_time(label, function, *args):

    start = perf_counter()

    result = function(*args)

    elapsed = perf_counter() - start

    print(f"{label:<40}: {elapsed:.3f} seconds")

    return result

print("=" * 65)
print("DASHBOARD PERFORMANCE BENCHMARK")
print("=" * 65)

# Test 1: Filter options

measure_time(
    "Filter options loading",
    get_filter_options
)

# Test 2: Unfiltered dashboard

measure_time(
    "Unfiltered dashboard data",
    get_filtered_dashboard_data
)

# Test 3: Filtered dashboard

filters = {
    "financial_year": "2024-25",
    "state": "Maharashtra",
    "industry": None,
    "status": None
}

measure_time(
    "Filtered dashboard data",
    get_filtered_dashboard_data,
    filters
)

# Test 4: Repeated filter selection

measure_time(
    "Repeated filtered query",
    get_filtered_dashboard_data,
    filters
)

# Test 5: Repeated unfiltered dashboard

measure_time(
    "Repeated unfiltered query",
    get_filtered_dashboard_data
)

print("=" * 65)
print("PERFORMANCE BENCHMARK COMPLETED")
print("=" * 65)