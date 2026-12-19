import sys
from pathlib import Path

sys.path.insert(
    0,
    str(
        Path(__file__).resolve().parent
        / "dashboard"
    )
)

from utils.map_utils import load_india_geojson

geojson = load_india_geojson()

print("=" * 75)
print("GEOJSON GEOMETRY DIAGNOSTICS")
print("=" * 75)

all_coordinates = []

clockwise = 0
counterclockwise = 0
unclosed_rings = 0


def signed_area(ring):

    return sum(
        ring[i][0] * ring[i + 1][1]
        - ring[i + 1][0] * ring[i][1]
        for i in range(len(ring) - 1)
    ) / 2


for feature in geojson["features"]:

    name = feature["properties"]["shapeName"]

    geometry = feature["geometry"]

    coordinates = geometry["coordinates"]

    if geometry["type"] == "Polygon":

        polygons = [coordinates]

    else:

        polygons = coordinates

    for polygon in polygons:

        for ring in polygon:

            all_coordinates.extend(ring)

            if ring[0] != ring[-1]:

                unclosed_rings += 1

        exterior_ring = polygon[0]

        area = signed_area(exterior_ring)

        if area < 0:

            clockwise += 1

        elif area > 0:

            counterclockwise += 1

    if name in (
        "Mahārāshtra",
        "Karnātaka",
        "Delhi"
    ):

        print(f"\nState: {name}")

        print("Geometry:", geometry["type"])

        print(
            "Sample coordinates:",
            polygons[0][0][:3]
        )


longitudes = [
    point[0]
    for point in all_coordinates
]

latitudes = [
    point[1]
    for point in all_coordinates
]


print("\n1. COORDINATE BOUNDARIES")

print("Minimum longitude:", min(longitudes))
print("Maximum longitude:", max(longitudes))
print("Minimum latitude:", min(latitudes))
print("Maximum latitude:", max(latitudes))


print("\n2. POLYGON ORIENTATION")

print("Clockwise exterior rings:", clockwise)

print(
    "Counterclockwise exterior rings:",
    counterclockwise
)

print("Unclosed rings:", unclosed_rings)


print("\n3. COORDINATE VALIDATION")

print(
    "Longitude range valid:",
    all(-180 <= x <= 180 for x in longitudes)
)

print(
    "Latitude range valid:",
    all(-90 <= y <= 90 for y in latitudes)
)

print(
    "Total coordinate points:",
    len(all_coordinates)
)

print("=" * 75)