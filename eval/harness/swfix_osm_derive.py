import json, sys, csv, collections, math
import numpy as np
sys.path.insert(0, 'C:/Users/tomto/workspaces/home_assignment_25x1/solution/core')
from osm_map import InfraMap
M = InfraMap()
d = json.load(open(sys.argv[1], encoding='utf-8')); E = d['elements']
nodes = {e['id']: (e['lat'], e['lon']) for e in E if e['type'] == 'node'}
ways = [e for e in E if e['type'] == 'way' and e.get('tags', {}).get('railway') in ('rail', 'construction')]
side = [w for w in ways if w['tags'].get('service') in ('siding', 'crossover') or w['tags'].get('railway') == 'construction']
main_ids = set()
for w in ways:
    if True:
        offs = [M.project(*nodes[n])[1] for n in w['nodes'] if n in nodes]
        if offs and np.median(offs) < 1.0: main_ids.add(w['id'])
main_nodes = set(n for w in ways if w['id'] in main_ids for n in w['nodes'])
print('ride-track ways (median off < 1 m from osm_infra track):', sorted(main_ids))
out = []
side = [w for w in side if w['id'] not in main_ids]
for w in side:
    ns = [n for n in w['nodes'] if n in nodes]
    pr = [M.project(*nodes[n]) for n in ns]
    near = [(n in main_nodes) or off <= 2.0 for n, (a, off) in zip(ns, pr)]
    for i, (n, (a, off)) in enumerate(zip(ns, pr)):
        if not near[i]: continue
        nb = [j for j in (i - 1, i + 1) if 0 <= j < len(ns)]
        if any(not near[j] for j in nb) or (len(nb) < 2 and len(ns) > 1 and not all(near)):
            out.append(dict(way=w['id'], kind=w['tags'].get('service') or 'construction(' + str(w['tags'].get('usage')) + ')', node=n, lat=nodes[n][0], lon=nodes[n][1], arc=round(a, 1), off_m=round(off, 2), shared=n in main_nodes))
    if all(near) and ns: print('way', w['id'], 'lies entirely within 2 m of the track (overlap, no join)')
for o in out: print(o)
json.dump(out, open(sys.argv[2], 'w', encoding='utf-8'), indent=1)
