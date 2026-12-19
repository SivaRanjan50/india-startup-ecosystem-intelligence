
from dashboard.data import get_geography_data

from time import perf_counter


print("=" * 65)
print("GEOGRAPHICAL ANALYSIS VALIDATION")
print("=" * 65)


# 1. Unfiltered geographical data

start = perf_counter()

data = get_geography_data()

print(
    f"\nQuery execution: "
    f"{perf_counter() - start:.3f} seconds"
)

print("\n1. GEOGRAPHICAL SUMMARY")

print(
    data["summary"].to_string(index=False)
)


# 2. State performance

print("\n2. TOP 5 STATES")

print(
    data["states"].head(5).to_string(index=False)
)


# 3. City performance

print("\n3. TOP 5 CITIES")

print(
    data["cities"].head(5).to_string(index=False)
)


# 4. National benchmark

print("\n4. NATIONAL BENCHMARK")

print(
    data["benchmark"].to_string(index=False)
)


# 5. Filtered geographical analysis

filters = {
    "financial_year": "2024-25",
    "state": "Maharashtra",
    "industry": "__ALL__",
    "status": "__ALL__"
}

filtered_data = get_geography_data(filters)

print("\n5. FILTERED SUMMARY")

print(
    filtered_data["summary"].to_string(index=False)
)

print("\n6. FILTERED CITY PERFORMANCE")

print(
    filtered_data["cities"].head().to_string(index=False)
)


# 6. Data reconciliation

states = data["states"]

status_total = (
    states["approved_startups"]
    + states["cancelled_startups"]
    + states["expired_startups"]
)

print("\n7. VALIDATION RESULTS")

print(
    "National record count:",
    states["total_startups"].sum() == 250033
)

print(
    "State count:",
    len(states) == 36
)

print(
    "Status reconciliation:",
    (status_total == states["total_startups"]).all()
)

print(
    "Filtered record count:",
    filtered_data["states"]["total_startups"].sum()
    == 6180
)

print(
    "Filtered city state validation:",
    filtered_data["cities"]["state"]
    .eq("Maharashtra").all()
)

print(
    "National benchmark preserved:",
    int(filtered_data["benchmark"].iloc[0]["national_total"])
    == 36440
)


print("=" * 65)
print("VALIDATION COMPLETED")
print("=" * 65)
