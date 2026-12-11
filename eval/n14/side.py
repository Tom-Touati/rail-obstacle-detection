"""Accuracy of each way to read the distance, at the same frames (association kept from the stored person labels): error in % of the distance."""
import pickle, sys
import numpy as np
import variants as X
X.F = float(sys.argv[3]); D = {s: pickle.load(open(f'{sys.argv[1]}/{s}.pkl', 'rb')) for s in sys.argv[2].split(',')}; E = {}
for s, R in D.items():
    H = {}
    for r in R:
        for b in r['blobs']:
            t = b['target']
            if t is None or b['h'] < 20 or (H.get(t) and r['index'] - H[t][1] > 6 and H.pop(t)): continue
            h = H.setdefault(t, [[], 0]); h[0].append((b['v'], b['top'], b['h'], r['v_h'], r['odo_exp'])); h[1] = r['index']
            if len(h[0]) >= 10:
                z = r['true'][t]['Z']
                for nm in sys.argv[4:]: E.setdefault(nm, []).append((z, (X.V[nm](h[0]) - r['odo_exp'] - z) / z * 100))
for nm, e in E.items():
    e = np.array(e); print(f'{nm:14s}', ' | '.join(f"{lo}-{hi} m {np.median(e[m,1]):+.0f}% typical {np.median(abs(e[m,1])):.0f}% [{np.percentile(e[m,1],10):+.0f},{np.percentile(e[m,1],90):+.0f}] n{m.sum()}" for lo, hi in ((20, 60), (60, 100), (100, 200), (200, 320)) for m in [(e[:, 0] >= lo) & (e[:, 0] < hi)] if m.any()))
