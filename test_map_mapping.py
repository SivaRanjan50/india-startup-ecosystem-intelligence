import sys

from pathlib import Path
from time import perf_counter
from collections import Counter

sys.path.insert(
    0,
    str(
        Path(__file__).resolve().parent
        / "dashboard"
    )
)

from data import get_geography_data

from utils.map_utils import (
    normalize_state_name,
    load_india_geojson,
    get_map_state_names
)

print("=" * 75)
print("INDIA GEOGRAPHICAL STATE MAPPING VALIDATION")
print("=" * 75)

# 1. Load database state records

data = get_geography_data()

states = data["states"].copy()

states["state_key"] = states["state"].apply(
    normalize_state_name
)

# 2. Load geographical boundaries

start = perf_counter()

geojson = load_india_geojson()

elapsed = perf_counter() - start

map_states = get_map_state_names()

database_states = set(
    states["state_key"]
)

print("\n1. SOURCE INFORMATION")

print(f"Database states: {len(database_states)}")

print(f"GeoJSON features: {len(geojson['features'])}")

print(f"Unique map states: {len(map_states)}")

print(f"GeoJSON loading time: {elapsed:.4f} seconds")

# 3. Compare state names

matched_states = database_states & map_states

missing_from_map = database_states - map_states

missing_from_database = map_states - database_states

print("\n2. STATE MAPPING RESULTS")

print(f"Matched states: {len(matched_states)}")

print(f"Missing from map: {len(missing_from_map)}")

print(
    f"Missing from database: "
    f"{len(missing_from_database)}"
)

print("\nUnmatched database states:")

print(sorted(missing_from_map))

print("\nUnmatched GeoJSON states:")

print(sorted(missing_from_database))

# 4. Check duplicate normalized names

map_keys = [
    feature["properties"]["state_key"]
    for feature in geojson["features"]
]

duplicate_map_keys = [
    key
    for key, count in Counter(map_keys).items()
    if count > 1
]

duplicate_database_keys = (
    states["state_key"].duplicated().sum()
)

# 5. Validate record coverage

matched_records = int(
    states.loc[
        states["state_key"].isin(matched_states),
        "total_startups"
    ].sum()
)

total_records = int(
    states["total_startups"].sum()
)

coverage = (
    100 * matched_records / total_records
    if total_records > 0
    else 0
)

print("\n3. STARTUP RECORD COVERAGE")

print(f"Total records: {total_records:,}")

print(f"Mapped records: {matched_records:,}")

print(f"Coverage: {coverage:.2f}%")

# 6. Final validation

print("\n4. VALIDATION RESULTS")

checks = {

    "Database state count":
        len(database_states) == 36,

    "GeoJSON state count":
        len(map_states) == 36,

    "Complete state mapping":
        len(matched_states) == 36,

    "No unmatched database states":
        len(missing_from_map) == 0,

    "No unmatched GeoJSON states":
        len(missing_from_database) == 0,

    "No duplicate map keys":
        len(duplicate_map_keys) == 0,

    "No duplicate database keys":
        duplicate_database_keys == 0,

    "Complete record coverage":
        matched_records == total_records == 250033
}

for label, passed in checks.items():

    print(
        f"{label:<40}"
        f"{'PASSED' if passed else 'FAILED'}"
    )

print("=" * 75)

if all(checks.values()):

    print("STATE MAPPING VALIDATION PASSED")

else:

    print("STATE MAPPING VALIDATION FAILED")

print("=" * 75)