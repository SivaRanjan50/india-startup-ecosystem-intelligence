
import sys

from pathlib import Path
from time import perf_counter

sys.path.insert(
    0,
    str(
        Path(__file__).resolve().parent
        / "dashboard"
    )
)

from data import get_geography_data

from views.india_map import create_india_map


print("=" * 75)
print("INDIA CHOROPLETH MAP VALIDATION")
print("=" * 75)


data = get_geography_data()

states = data["states"]


# 1. Startup volume map

start = perf_counter()

volume_map = create_india_map(states)

print("\n1. STARTUP VOLUME MAP")

print(
    f"Generation time: "
    f"{perf_counter() - start:.4f} seconds"
)

print("Map traces:", len(volume_map.data))

print(
    "Mapped states:",
    len(volume_map.data[1].locations)
)


# 2. Approval percentage map

start = perf_counter()

approval_map = create_india_map(
    states,
    metric="approval_percentage"
)

print("\n2. APPROVAL RATE MAP")

print(
    f"Generation time: "
    f"{perf_counter() - start:.4f} seconds"
)


# 3. Filtered map

filters = {
    "financial_year": "2024-25",
    "state": "Maharashtra",
    "industry": "__ALL__",
    "status": "__ALL__"
}

filtered_data = get_geography_data(filters)

filtered_map = create_india_map(
    filtered_data["states"]
)

print("\n3. FILTERED MAP")

print(
    "Base map regions:",
    len(filtered_map.data[0].locations)
)

print(
    "Highlighted regions:",
    len(filtered_map.data[1].locations)
)

print(
    "Filtered records:",
    int(filtered_data["states"]["total_startups"].sum())
)


# 4. Empty-data map

empty_map = create_india_map(
    states.iloc[0:0]
)


# 5. Validation

checks = {

    "All base boundaries available":
        len(volume_map.data[0].locations) == 36,

    "All analytical regions mapped":
        len(volume_map.data[1].locations) == 36,

    "Approval mode available":
        approval_map.data[1].zmax == 100,

    "Filtered boundaries preserved":
        len(filtered_map.data[0].locations) == 36,

    "Single state highlighting":
        len(filtered_map.data[1].locations) == 1,

    "Filtered record validation":
        int(filtered_data["states"]["total_startups"].sum())
        == 6180,

    "Empty map handled":
        len(empty_map.data) == 1
}


print("\n4. VALIDATION RESULTS")

for label, passed in checks.items():

    print(
        f"{label:<40}"
        f"{'PASSED' if passed else 'FAILED'}"
    )


print("=" * 75)

print(
    "MAP VALIDATION PASSED"
    if all(checks.values())
    else "MAP VALIDATION FAILED"
)

print("=" * 75)


# Open actual interactive map in browser

if all(checks.values()):

    output_path = (
        Path(__file__).resolve().parent
        / "india_map_preview.html"
    )

    volume_map.write_html(
        str(output_path),
        include_plotlyjs=True,
        full_html=True,
        auto_open=True
    )

    print("\nInteractive map exported successfully.")
    print(f"HTML file: {output_path}")
