import sys
import time

from pathlib import Path

sys.path.insert(
    0,
    str(Path(__file__).resolve().parent / "dashboard")
)

from utils.map_utils import (
    load_india_geojson,
    MAP_PATH
)

from data import get_geography_data
from views.india_map import create_india_map
from views.geography import create_geography_page
from plotly.utils import PlotlyJSONEncoder

import json
from dash import Dash

# Initialize Dash for static asset URL resolution
test_app = Dash(
    __name__,
    assets_folder=str(
        Path(__file__).resolve().parent
        / "dashboard"
        / "assets"
    )
)


print("=" * 70)
print("INDIA MAP - PERFORMANCE DIAGNOSTICS")
print("=" * 70)


# =====================================================
# 1. GEOJSON FILE SIZE
# =====================================================

file_size = MAP_PATH.stat().st_size / (1024 ** 2)

print(f"\nGeoJSON file size: {file_size:.3f} MB")


# =====================================================
# 2. GEOJSON LOADING PERFORMANCE
# =====================================================

load_india_geojson.cache_clear()

start = time.perf_counter()

geojson = load_india_geojson()

elapsed = time.perf_counter() - start

print(f"Initial GeoJSON loading: {elapsed:.4f} sec")
print(f"Geographical features: {len(geojson['features'])}")

start = time.perf_counter()

load_india_geojson()

elapsed = time.perf_counter() - start

print(f"Cached GeoJSON loading: {elapsed:.6f} sec")


# =====================================================
# 3. MAP AND PAGE PERFORMANCE
# =====================================================

scenarios = [
    ("National view", {}),
    ("Select Maharashtra", {"state": "Maharashtra"}),
    ("Deselect Maharashtra", {}),
    ("Select Karnataka", {"state": "Karnataka"}),
    ("Deselect Karnataka", {}),
    ("Repeat Maharashtra", {"state": "Maharashtra"})
]


for label, filters in scenarios:

    print("\n" + "-" * 70)
    print(label)
    print("-" * 70)

    # Data retrieval

    start = time.perf_counter()

    data = get_geography_data(filters)

    data_time = time.perf_counter() - start


    # Map generation

    start = time.perf_counter()

    fig = create_india_map(data["states"])

    map_time = time.perf_counter() - start


    # Map serialization

    start = time.perf_counter()

    map_json = fig.to_json()

    serialization_time = time.perf_counter() - start

    map_size = len(
        map_json.encode("utf-8")
    ) / (1024 ** 2)


    # Complete page generation

    start = time.perf_counter()

    page = create_geography_page(filters)

    page_time = time.perf_counter() - start


    # Complete page serialization

    start = time.perf_counter()

    page_json = json.dumps(
        page,
        cls=PlotlyJSONEncoder
    )

    page_serialization_time = (
        time.perf_counter() - start
    )

    page_size = len(
        page_json.encode("utf-8")
    ) / (1024 ** 2)


    print(f"Data retrieval:        {data_time:.4f} sec")
    print(f"Map generation:        {map_time:.4f} sec")
    print(f"Map serialization:     {serialization_time:.4f} sec")
    print(f"Map payload size:      {map_size:.3f} MB")
    print(f"Full page generation:  {page_time:.4f} sec")
    print(f"Page serialization:    {page_serialization_time:.4f} sec")
    print(f"Full page payload:     {page_size:.3f} MB")


print("\n" + "=" * 70)
print("PERFORMANCE DIAGNOSTICS COMPLETED")
print("=" * 70)