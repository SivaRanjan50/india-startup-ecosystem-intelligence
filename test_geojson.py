import json
from pathlib import Path
from collections import Counter

MAP_PATH = (
    Path(__file__).resolve().parent
    / "dashboard"
    / "assets"
    / "maps"
    / "india_states.geojson"
)

print("=" * 65)
print("INDIA GEOJSON VALIDATION")
print("=" * 65)

with MAP_PATH.open("r", encoding="utf-8-sig") as file:
    geojson = json.load(file)

features = geojson.get("features", [])

print("\n1. FILE INFORMATION")
print(f"File exists: {MAP_PATH.exists()}")
print(f"File size: {MAP_PATH.stat().st_size / 1024:.2f} KB")
print(f"GeoJSON type: {geojson.get('type')}")
print(f"Total features: {len(features)}")

print("\n2. PROPERTY STRUCTURE")

if features:
    print(features[0].get("properties", {}))

print("\n3. STATE / UT NAMES")

names = []

for index, feature in enumerate(features, start=1):

    properties = feature.get("properties", {})

    name = properties.get("shapeName", "UNKNOWN")

    names.append(name)

    print(f"{index:02d}. {name}")

print("\n4. GEOMETRY TYPES")

geometry_types = Counter(
    (feature.get("geometry") or {}).get("type")
    for feature in features
)

for geometry, count in geometry_types.items():
    print(f"{geometry}: {count}")

print("\n5. VALIDATION RESULTS")

print(
    "Valid FeatureCollection:",
    geojson.get("type") == "FeatureCollection"
)

print("Expected feature count:", len(features) == 36)

print("Unique state names:", len(set(names)) == 36)

print("Missing state names:", names.count("UNKNOWN"))

print(
    "Valid geometry types:",
    all(
        geometry in ("Polygon", "MultiPolygon")
        for geometry in geometry_types
    )
)

print("=" * 65)
print("GEOJSON VALIDATION COMPLETED")
print("=" * 65)