
import sys

from pathlib import Path
from time import perf_counter
from statistics import median

sys.path.insert(
    0,
    str(Path(__file__).resolve().parent / "dashboard")
)

from data import (
    get_geography_data,
    clear_dashboard_cache,
    warm_up_connection
)

from views.geography import (
    create_geography_page,
    create_state_ranking,
    create_benchmark_chart,
    create_city_ranking,
    create_status_composition,
    create_state_table
)


# =========================================================
# 1. PERFORMANCE MEASUREMENT FUNCTION
# =========================================================

def measure(
    label,
    function,
    *args,
    repeats=1,
    before_each=None
):

    timings = []

    result = None

    for _ in range(repeats):

        if before_each is not None:
            before_each()

        start = perf_counter()

        result = function(*args)

        elapsed = perf_counter() - start

        timings.append(elapsed)

    print(
        f"{label:<35}"
        f" | Min: {min(timings):.4f}s"
        f" | Median: {median(timings):.4f}s"
        f" | Max: {max(timings):.4f}s"
        f" | Runs: {repeats}"
    )

    return result


print("=" * 100)
print("GEOGRAPHICAL DASHBOARD PERFORMANCE PROFILING")
print("=" * 100)


# =========================================================
# 2. DATABASE CONNECTION
# =========================================================

print("\n1. DATABASE CONNECTION")

measure(
    "Initial connection",
    warm_up_connection
)

measure(
    "Repeated connection",
    warm_up_connection,
    repeats=5
)


# =========================================================
# 3. DATA RETRIEVAL PERFORMANCE
# =========================================================

print("\n2. DATA RETRIEVAL")

data = measure(
    "Uncached geographical data",
    get_geography_data,
    repeats=5,
    before_each=clear_dashboard_cache
)

measure(
    "Cached geographical data",
    get_geography_data,
    repeats=5
)


# =========================================================
# 4. VISUALIZATION PERFORMANCE
# =========================================================

print("\n3. VISUALIZATION GENERATION")

states = data["states"]

cities = data["cities"]

benchmark = float(
    data["benchmark"].iloc[0][
        "national_approval_percentage"
    ]
)


# Measure first-use Plotly initialization separately

measure(
    "Initial Plotly chart",
    create_state_ranking,
    states
)


# Measure normal chart generation

measure(
    "State ranking chart",
    create_state_ranking,
    states,
    repeats=5
)

measure(
    "Regional benchmark chart",
    create_benchmark_chart,
    states,
    benchmark,
    repeats=5
)

measure(
    "City ranking chart",
    create_city_ranking,
    cities,
    repeats=5
)

measure(
    "Recognition status chart",
    create_status_composition,
    states,
    repeats=5
)

measure(
    "State performance table",
    create_state_table,
    states,
    benchmark,
    False,
    repeats=5
)


# =========================================================
# 5. COMPLETE PAGE GENERATION
# =========================================================

print("\n4. COMPLETE PAGE GENERATION")

measure(
    "Uncached geographical page",
    create_geography_page,
    repeats=5,
    before_each=clear_dashboard_cache
)

measure(
    "Cached geographical page",
    create_geography_page,
    repeats=5
)


# =========================================================
# 6. FILTER PERFORMANCE
# =========================================================

print("\n5. FILTER PERFORMANCE")

filters = {

    "financial_year": "2024-25",

    "state": "Maharashtra",

    "industry": "__ALL__",

    "status": "__ALL__"
}


measure(
    "Uncached filtered page",
    create_geography_page,
    filters,
    repeats=5,
    before_each=clear_dashboard_cache
)

measure(
    "Cached filtered page",
    create_geography_page,
    filters,
    repeats=5
)


# =========================================================
# 7. COMPLETION
# =========================================================

print("\n" + "=" * 100)
print("PERFORMANCE PROFILING COMPLETED")
print("=" * 100)
