"""Build solution_v15/osm_infra.json from tools/osm/osm_raw.json (OpenStreetMap, ODbL; fetched 2026-12-08 with the
user's approval). Contents: the polyline of the OSM railway way our track follows (chosen as the way with the most
INS points within 5 m: way 1431150521, 'Eastern Railway', railway=construction, median 1.8 m from the INS path) and the
points where mapped bridges cross that polyline (crossing distance < 3 m). No ride labels are used."""
import json, math, os
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); PKG = os.path.abspath(os.path.join(HERE, '..', '..'))
d = json.load(open(os.path.join(HERE, 'osm_raw.json')))
m = json.load(open(os.path.join(HERE, 'osm_along_track.json')))
best = max(m['rails'], key=lambda r: r['share_within_5m'])
track = next(e for e in d['elements'] if e['id'] == best['id'])
tl = [(p['lat'], p['lon']) for p in track['geometry']]
lat0 = tl[0][0]
def xy(lat, lon): return ((lon - tl[0][1]) * 111320.0 * math.cos(math.radians(lat0)), (lat - tl[0][0]) * 110574.0)
T = np.array([xy(*p) for p in tl])
feats = []
for e in d['elements']:
    t = e.get('tags', {})
    if 'bridge' not in t or not e.get('geometry'): continue
    B = np.array([xy(p['lat'], p['lon']) for p in e['geometry']])
    bestd, bestp = 1e9, None
    for i in range(len(T) - 1):            # closest approach between track segment i and bridge vertices/segments
        a, b = T[i], T[i + 1]
        for j in range(len(B) - 1):
            for s in np.linspace(0, 1, 21):
                q = B[j] + s * (B[j + 1] - B[j])
                v = b - a; tt = np.clip(np.dot(q - a, v) / max(np.dot(v, v), 1e-9), 0, 1)
                pt = a + tt * v; dd = np.linalg.norm(q - pt)
                if dd < bestd: bestd, bestp = dd, pt
    if bestd < 3.0:
        lat = tl[0][0] + bestp[1] / 110574.0; lon = tl[0][1] + bestp[0] / (111320.0 * math.cos(math.radians(lat0)))
        feats.append(dict(kind='bridge', osm_id=e['id'], tags={k: v for k, v in t.items() if k in ('highway', 'bridge', 'layer', 'name')},
                          lat=round(lat, 7), lon=round(lon, 7)))
out = dict(source='OpenStreetMap (ODbL), Overpass query of the ride bounding box, 2026-12-08', track_way=best['id'],
           track_median_dist_to_ins_m=best['median_dist_m'], track=[[round(a, 7), round(b, 7)] for a, b in tl], features=feats)
json.dump(out, open(os.path.join(PKG, 'solution_v15', 'osm_infra.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=True)
print(len(tl), 'track nodes;', feats)
