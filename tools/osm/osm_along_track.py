"""Relate the OSM elements (tools/osm/osm_raw.json) to the ride: distance of the INS path to each OSM railway line,
and along-track positions (odometer m) where bridges cross the path. Writes tools/osm/osm_along_track.json.
Offline; the INS path is used here only to evaluate how well the map matches."""
import json, math, os, sys
import numpy as np
PKG = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
sys.path.insert(0, os.path.join(PKG, 'tools', 'dashboard'))
from build_data import load_ins
ins, *_ = load_ins()
lat0, lon0 = ins['lat'][0], ins['lon'][0]
def en(lat, lon):
    return ((np.asarray(lon) - lon0) * 111320.0 * math.cos(math.radians(lat0)), (np.asarray(lat) - lat0) * 110574.0)
px, py = en(ins['lat'], ins['lon']); odo = np.array(ins['odo'])
d = json.load(open(os.path.join(os.path.dirname(__file__), 'osm_raw.json')))
def seg_dist(x, y, xs, ys):
    best = 1e9
    for i in range(len(xs) - 1):
        ax, ay, bx, by = xs[i], ys[i], xs[i + 1], ys[i + 1]
        vx, vy = bx - ax, by - ay; L = vx * vx + vy * vy
        t = 0 if L == 0 else max(0, min(1, ((x - ax) * vx + (y - ay) * vy) / L))
        best = min(best, math.hypot(x - ax - t * vx, y - ay - t * vy))
    return best
out = {'rails': [], 'bridges': []}
for e in d['elements']:
    t = e.get('tags', {}); g = e.get('geometry', [])
    if not g: continue
    xs, ys = en([p['lat'] for p in g], [p['lon'] for p in g])
    if 'railway' in t and 'bridge' not in t:
        dist = np.array([seg_dist(x, y, xs, ys) for x, y in zip(px[::10], py[::10])])
        out['rails'].append(dict(id=e['id'], railway=t.get('railway'), name=t.get('name'), n_nodes=len(g),
                                 median_dist_m=round(float(np.median(dist)), 2), p90_dist_m=round(float(np.percentile(dist, 90)), 2),
                                 share_within_5m=round(float(np.mean(dist < 5)), 3)))
    if 'bridge' in t:
        # along-track position where the bridge's centreline passes closest to the path
        best = (1e9, None)
        for x, y, o in zip(px, py, odo):
            dd = seg_dist(x, y, xs, ys)
            if dd < best[0]: best = (dd, o)
        out['bridges'].append(dict(id=e['id'], kind=t.get('highway') or t.get('railway') or t.get('man_made'), name=t.get('name'),
                                   closest_m=round(best[0], 1), odometer_m=round(float(best[1]), 1)))
json.dump(out, open(os.path.join(os.path.dirname(__file__), 'osm_along_track.json'), 'w'), indent=1)
print(json.dumps(out, indent=1, ensure_ascii=True))
