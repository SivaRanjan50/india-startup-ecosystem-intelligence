
import sys

from pathlib import Path
from time import perf_counter

sys.path.insert(
    0,
    str(Path(__file__).resolve().parent / "dashboard")
)

import data


# =========================================================
# 1. SQL QUERY PROFILING
# =========================================================

original_load_data = data.load_data

query_counter = 0

query_names = {

    1: "State aggregation",

    2: "City aggregation",

    3: "National benchmark"
}


def profiled_load_data(query, params=None):

    global query_counter

    query_counter += 1

    query_name = query_names.get(
        query_counter,
        f"Query {query_counter}"
    )

    start = perf_counter()

    result = original_load_data(
        query,
        params
    )

    elapsed = perf_counter() - start

    print(
        f"{query_name:<30}"
        f"{elapsed:>10.3f} sec"
        f" | Rows: {len(result):,}"
    )

    return result


# Temporarily profile SQL calls in this test process

data.load_data = profiled_load_data


# =========================================================
# 2. PERFORMANCE TEST
# =========================================================

def run_test(label, filters=None):

    global query_counter

    query_counter = 0

    data.clear_dashboard_cache()

    print("\n" + label)
    print("-" * 65)

    start = perf_counter()

    result = data.get_geography_data(filters)

    elapsed = perf_counter() - start

    print("-" * 65)

    print(
        f"{'Total execution':<30}"
        f"{elapsed:>10.3f} sec"
    )

    print(
        "Total startup records:",
        int(
            result["summary"].iloc[0][
                "total_startups"
            ]
        )
    )


# =========================================================
# 3. EXECUTE PERFORMANCE TESTS
# =========================================================

print("=" * 65)
print("GEOGRAPHICAL SQL PERFORMANCE INVESTIGATION")
print("=" * 65)

try:

    # First execution without explicit connection warm-up

    run_test(
        "TEST 1: INITIAL EXECUTION"
    )

    # Repeat without Python result cache

    run_test(
        "TEST 2: REPEATED UNFILTERED EXECUTION"
    )

    run_test(
        "TEST 3: REPEATED UNFILTERED EXECUTION"
    )

    # Filtered execution

    run_test(

        "TEST 4: FILTERED EXECUTION",

        {

            "financial_year": "2024-25",

            "state": "Maharashtra",

            "industry": None,

            "status": None
        }
    )

finally:

    data.load_data = original_load_data


print("\n" + "=" * 65)
print("SQL PERFORMANCE INVESTIGATION COMPLETED")
print("=" * 65)
