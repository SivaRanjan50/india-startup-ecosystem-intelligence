import json
import unicodedata
from pathlib import Path
from functools import lru_cache
from time import perf_counter

MAP_PATH = Path(__file__).resolve().parents[1] / 'assets' / 'maps' / 'india_states_optimized.geojson'


def normalize_state_name(value):
    if value is None:
        return ''
    normalized = unicodedata.normalize('NFKD', str(value).strip())
    normalized = ''.join(c for c in normalized if not unicodedata.combining(c))
    return ' '.join(normalized.split()).casefold()


# Retained for offline geometry preprocessing.
def signed_ring_area(ring):
    return sum(ring[i][0] * ring[i+1][1] - ring[i+1][0] * ring[i][1]
               for i in range(len(ring)-1)) / 2


def orient_ring(ring, clockwise=True):
    if not ring:
        return ring
    if ring[0] != ring[-1]:
        ring = ring + [ring[0]]
    area = signed_ring_area(ring)
    if (clockwise and area > 0) or (not clockwise and area < 0):
        return ring[::-1]
    return ring


def orient_polygon(polygon):
    return [orient_ring(ring, clockwise=(i == 0)) for i, ring in enumerate(polygon)]


def correct_geometry_orientation(geometry):
    if geometry.get('type') == 'Polygon':
        geometry['coordinates'] = orient_polygon(geometry['coordinates'])
    elif geometry.get('type') == 'MultiPolygon':
        geometry['coordinates'] = [orient_polygon(p) for p in geometry['coordinates']]
    return geometry


@lru_cache(maxsize=1)
def load_india_geojson():
    started = perf_counter()
    with MAP_PATH.open('r', encoding='utf-8-sig') as file:
        geojson = json.load(file)
    loaded = perf_counter()
    if geojson.get('type') != 'FeatureCollection':
        raise ValueError('Invalid India GeoJSON structure.')
    features = geojson.get('features', [])
    keys = []
    for feature in features:
        properties = feature['properties']
        key = properties.get('state_key')
        if not isinstance(key, str) or not key or key != normalize_state_name(key):
            raise ValueError('Optimized GeoJSON has a missing or invalid state_key.')
        if 'shapeName' in properties and key != normalize_state_name(properties['shapeName']):
            raise ValueError('Optimized GeoJSON state_key does not match shapeName.')
        keys.append(key)
    if len(keys) != 36 or len(set(keys)) != 36:
        raise ValueError('Expected 36 unique state/UT features in the optimized GeoJSON.')
    finished = perf_counter()
    print(f'[MAP PROFILE] geojson_read_parse={(loaded-started)*1000:.2f} ms')
    print(f'[MAP PROFILE] state_key_validation={(finished-loaded)*1000:.2f} ms')
    print(f'[MAP PROFILE] geojson_load_total={(finished-started)*1000:.2f} ms | features={len(keys)}')
    return geojson


def get_map_state_names():
    return {feature['properties']['state_key'] for feature in load_india_geojson()['features']}
