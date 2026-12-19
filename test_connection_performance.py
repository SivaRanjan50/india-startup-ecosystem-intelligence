
from time import perf_counter

from dashboard.data import (
    engine,
    get_filter_options,
    clear_dashboard_cache
)


print("=" * 65)
print("DATABASE CONNECTION PERFORMANCE ANALYSIS")
print("=" * 65)


# 1. Initial database connection

start = perf_counter()

with engine.connect() as conn:
    conn.exec_driver_sql("SELECT 1")

elapsed = perf_counter() - start

print(f"Initial database connection : {elapsed:.3f} seconds")


# 2. Reused database connection

start = perf_counter()

with engine.connect() as conn:
    conn.exec_driver_sql("SELECT 1")

elapsed = perf_counter() - start

print(f"Pooled database connection  : {elapsed:.3f} seconds")


# 3. Filter options with warm connection

clear_dashboard_cache()

start = perf_counter()

options = get_filter_options()

elapsed = perf_counter() - start

print(f"Uncached filter options     : {elapsed:.3f} seconds")


# 4. Cached filter options

start = perf_counter()

options = get_filter_options()

elapsed = perf_counter() - start

print(f"Cached filter options       : {elapsed:.6f} seconds")


# 5. Validate filter counts

print("\nFILTER VALIDATION")

print("Financial years:", len(options["years"]))
print("States:", len(options["states"]))
print("Industries:", len(options["industries"]))


print("=" * 65)
print("PERFORMANCE ANALYSIS COMPLETED")
print("=" * 65)
