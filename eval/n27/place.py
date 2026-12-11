"""N27: how good is the remembered place of the bodies? Error against the known place (scenes: pasting position; ride: hindsight labels, roughly placed). Evaluation only.
    python eval/n27/place.py <run dir> <truth_boxes.json> <names...>"""
import collections, json, os, pickle, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'n1')); from credits import owner, SC
run, tr = sys.argv[1:3]; T = json.load(open(tr))
for n in sys.argv[3:]:
    R = pickle.load(open(f'{run}/{n}.pkl', 'rb')); k = n.split('+')[0]; tb = T[SC.get(k, k)]; D = collections.defaultdict(list); ids = {}
    for f in R:
        for b in f['bodies']['list']:
            if not b['now']: continue
            x = b['box']; w = owner(dict(u=x['u'], w=x['w'], top=x['v'] - x['h'], v=x['v']), tb[f['index']]); nm = w['name'] if w else 'none'; s = w['s'] if w else np.nan; Z = s - f['odo_exp'] if w else np.nan
            ids.setdefault(b['id'], collections.Counter())[nm] += 1; own = max((t for t in b['fit'].values()), default=np.nan)
            D[nm].append((Z, (b['s'] - s) / Z if w else np.nan, b['sd'] / max(b['s'] - f['odo_exp'], 1), b['n'], x['v'] - (w['v'] if w else np.nan), f['bodies']['hor'] - f['v_h'], x['h'] / w['h'] if w else np.nan))
    print('==', n, 'tracks', len(ids), 'lasting >=20:', sum(sum(c.values()) >= 20 for c in ids.values()), 'mixed (second owner > 20 %):', sum(len(c) > 1 and sorted(c.values())[-2] > .2 * sum(c.values()) and sum(c.values()) >= 20 for c in ids.values()))
    for nm, d in sorted(D.items()):
        d = np.array(d)
        for lo, hi in ((0, 200), (200, 400), (400, 800)) if nm != 'none' else ((0, 1),):
            q = d[(d[:, 0] >= lo) & (d[:, 0] < hi)] if nm != 'none' else d
            if len(q) >= 10: e = q[q[:, 3] >= 10]; e = e if len(e) else q; print(f'  {nm[:14]:14} {lo:3}-{hi:3} m n {len(q):4} | place error % median {100 * np.median(e[:, 1]):6.1f}, 16-84 {100 * np.percentile(e[:, 1], 16):6.1f} .. {100 * np.percentile(e[:, 1], 84):6.1f} | own sd % {100 * np.median(e[:, 2]):5.1f} | foot - true px {np.median(q[:, 4]):5.1f} (sd {np.std(q[:, 4]):4.1f}) | height ratio {np.median(q[:, 6]):4.2f}')
