"""Fetch OpenStreetMap railway infrastructure around the ride (user approved sending the ride's bounding box to the
public Overpass API, 2026-12-08). Saves the raw response to tools/osm/osm_raw.json. Offline preparation only."""
import csv, json, os, urllib.parse, urllib.request
PKG = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
lat, lon = [], []
for r in csv.DictReader(open(os.path.join(PKG, 'ins.csv'))):
    lat.append(float(r['lat_deg'])); lon.append(float(r['lon_deg']))
m = 0.006   # ~650 m margin: covers the track ahead of the last position
bbox = (min(lat) - m, min(lon) - m, max(lat) + m, max(lon) + m)
q = f"""[out:json][timeout:60];
(
  way["railway"~"rail|light_rail|construction|proposed"]({bbox[0]},{bbox[1]},{bbox[2]},{bbox[3]});
  node["railway"~"switch|railway_crossing|level_crossing|crossing|signal|buffer_stop|milestone"]({bbox[0]},{bbox[1]},{bbox[2]},{bbox[3]});
  way["bridge"]({bbox[0]},{bbox[1]},{bbox[2]},{bbox[3]});
);
out body geom;"""
req = urllib.request.Request('https://overpass-api.de/api/interpreter', data=urllib.parse.urlencode({'data': q}).encode(),
                             headers={'User-Agent': 'rail-obstacle-assignment/0.1'})
d = json.load(urllib.request.urlopen(req, timeout=120))
json.dump(d, open(os.path.join(os.path.dirname(__file__), 'osm_raw.json'), 'w'))
from collections import Counter
c = Counter()
for e in d['elements']:
    t = e.get('tags', {})
    c[(e['type'], t.get('railway') or ('bridge:' + t.get('highway', t.get('man_made', '?')) if 'bridge' in t else '?'))] += 1
print('bbox', [round(x, 5) for x in bbox]); print(len(d['elements']), 'elements'); print(c.most_common(30))
