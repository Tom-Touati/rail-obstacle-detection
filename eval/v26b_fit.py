"""B7: blob evidence per score step, fitted on DEV only -> solution_v26/blob_llr.json.   python eval/v26b_fit.py TAG"""
import sys
from v26b_score import *
EDGES = [0.024, 0.05, 0.1, 0.2]
R = json.load(open(f'{D}{sys.argv[1]}_DEV.json'))
step = lambda s: int(np.searchsorted(EDGES, s, 'right'))
no, nc, so, sc = np.zeros(5), np.zeros(5), [0, 0], [0, 0]
per = collections.defaultdict(lambda: np.zeros(5))
for f in R:
    sq = f['src'].startswith('scen')
    for o in f['objs']:
        if (sq and not 28 <= o['z'] <= 200) or abs(o['lat']) > 1:
            continue
        m = [b for b in f['blobs'] if usable(f, b) and hits(f, b, o)]; b = max(m, key=lambda b: b['score']) if m else None
        per[o['name'] if sq else f['src'] + o['kind']][step(b['score']) if b else 0] += 1
        if b and sq and b['score'] >= EDGES[0]:
            so[int(b.get('hits', 0) >= 8)] += 1
    if f['src'] in CLEAR + ('ride_stretch',):
        m = [b for b in f['blobs'] if usable(f, b) and not explained(f, b)]; b = max(m, key=lambda b: b['score']) if m else None
        nc[step(b['score']) if b else 0] += 1
        if b and f['src'] == 'ride_stretch':
            sc[int(b.get('hits', 0) >= 8)] += 1
po = np.mean([(v + 0.2) / (v.sum() + 1) for v in per.values()], 0)        # every object counts the same
pc = (nc + 1) / (nc.sum() + 5); llr = np.log(po / pc); llr[1:] = np.maximum.accumulate(llr[1:])
ps, pu = (so[1] + 1) / (sum(so) + 2), (so[0] + 1) / (sum(so) + 2)
out = dict(edges=EDGES, llr=[round(float(x), 2) for x in llr], share_object=po.round(3).tolist(), share_clear=pc.round(4).tolist(), n_clear=int(nc.sum()), clear_counts=nc.astype(int).tolist(),
           steady_llr=round(float(np.log(ps / ((sc[1] + 1) / (sum(sc) + 2)))), 2), steady_counts=dict(object=so, clear=sc), source=f'DEV only, {sys.argv[1]}, eval/v26b_fit.py; step 0 (no blob) is reported but never used as evidence against an object')
json.dump(out, open(PKG + '/solution_v26/blob_llr.json', 'w'), indent=1); print(json.dumps(out, indent=1))
