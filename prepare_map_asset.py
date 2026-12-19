import sys
import json
import time

from pathlib import Path


# =====================================================
# 1. PROJECT CONFIGURATION
# =====================================================

PROJECT_ROOT = Path(__file__).resolve().parent

DASHBOARD_PATH = PROJECT_ROOT / "dashboard"

sys.path.insert(0, str(DASHBOARD_PATH))

from utils.map_utils import (
    load_india_geojson,
    MAP_PATH
)


OUTPUT_PATH = (
    DASHBOARD_PATH
    / "assets"
    / "maps"
    / "india_states_optimized.geojson"
)


print("=" * 70)
print("INDIA MAP - STATIC GEOJSON ASSET PREPARATION")
print("=" * 70)

start = time.perf_counter()


# =====================================================
# 2. LOAD CORRECTED GEOJSON
# =====================================================

geojson = load_india_geojson()

features = geojson["features"]

print(f"\nSource file: {MAP_PATH.name}")
print(f"Total geographical features: {len(features)}")


# =====================================================
# 3. REMOVE UNUSED FEATURE PROPERTIES
# =====================================================

optimized_features = []

for feature in features:

    optimized_features.append(
        {
            "type": "Feature",

            "properties": {
                "shapeName": feature["properties"]["shapeName"],
                "state_key": feature["properties"]["state_key"]
            },

            "geometry": feature["geometry"]
        }
    )


optimized_geojson = {
    "type": "FeatureCollection",
    "features": optimized_features
}


# =====================================================
# 4. SAVE STATIC GEOJSON ASSET
# =====================================================

OUTPUT_PATH.parent.mkdir(
    parents=True,
    exist_ok=True
)

with OUTPUT_PATH.open(
    "w",
    encoding="utf-8"
) as file:

    json.dump(
        optimized_geojson,
        file,
        ensure_ascii=False,
        separators=(",", ":"),
        allow_nan=False
    )


# =====================================================
# 5. VALIDATE GENERATED ASSET
# =====================================================

with OUTPUT_PATH.open(
    "r",
    encoding="utf-8"
) as file:

    saved_geojson = json.load(file)


saved_features = saved_geojson["features"]

original_keys = {
    feature["properties"]["state_key"]
    for feature in features
}

saved_keys = {
    feature["properties"]["state_key"]
    for feature in saved_features
}


valid_geometry = all(
    feature["geometry"]["type"] in (
        "Polygon",
        "MultiPolygon"
    )
    and bool(feature["geometry"]["coordinates"])
    for feature in saved_features
)


geometry_preserved = all(
    original["geometry"] == saved["geometry"]
    for original, saved in zip(
        features,
        saved_features
    )
)


checks = {
    "Valid FeatureCollection":
        saved_geojson["type"] == "FeatureCollection",

    "All 36 regions preserved":
        len(saved_features) == len(features) == 36,

    "State keys preserved":
        original_keys == saved_keys,

    "Unique state keys":
        len(saved_keys) == len(saved_features),

    "Valid geometry types":
        valid_geometry,

    "Original corrected geometry preserved":
        geometry_preserved
}


# =====================================================
# 6. FILE SIZE COMPARISON
# =====================================================

original_size = MAP_PATH.stat().st_size

optimized_size = OUTPUT_PATH.stat().st_size

reduction = (
    (original_size - optimized_size)
    / original_size
) * 100


print("\n" + "-" * 70)
print("FILE SIZE COMPARISON")
print("-" * 70)

print(
    f"Original file:  "
    f"{original_size / (1024 ** 2):.4f} MB"
)

print(
    f"Optimized file: "
    f"{optimized_size / (1024 ** 2):.4f} MB"
)

print(f"File size reduction: {reduction:.2f}%")


# =====================================================
# 7. VALIDATION RESULTS
# =====================================================

print("\n" + "-" * 70)
print("VALIDATION RESULTS")
print("-" * 70)

for name, passed in checks.items():

    print(
        f"{name}: "
        f"{'PASSED' if passed else 'FAILED'}"
    )


elapsed = time.perf_counter() - start

print(f"\nExecution time: {elapsed:.4f} sec")
print(f"Output file: {OUTPUT_PATH}")

print("=" * 70)

if all(checks.values()):

    print("STATIC GEOJSON ASSET PREPARATION SUCCESSFUL")

else:

    raise RuntimeError(
        "GeoJSON asset validation failed."
    )

print("=" * 70)