"""N20b: evidence of the average (N6's curve of v25's crop score + the network's calibrated log-odds, halved), fitted like N6's curve on N20's DEV outside data. python fit_avg.py DIR out.json   (DIR: dev_meta.pkl, maps_dev, i4_r18dist_dev.npz, calib.json)"""
import json, math, pickle, sys
import numpy as np
import common  # noqa: F401
from score import n6curve, v25_scores
EDGES = [-4, -2, -1, 0, .5, 1, 1.5, 2, 3]


def wilson_lo(k, n, z=1.96):
    p = k / n; return (p + z * z / 2 / n - z * math.sqrt(p * (1 - p) / n + z * z / 4 / n / n)) / (1 + z * z / n)


def fit(pos, neg):
    h = lambda v: np.bincount(np.searchsorted(EDGES, v), minlength=len(EDGES) + 1) + .5; a, b = h(pos), h(neg); cap = math.log(wilson_lo(int((pos > 1).sum()), len(pos)) / (3 / len(neg))); g = [[math.log(x / a.sum() / (y / b.sum())), x + y, 1] for x, y in zip(a, b)]; i = 0
    while i < len(g) - 1:                                                  # pool adjacent violators
        if g[i][0] > g[i + 1][0]:
            y = g.pop(i + 1); g[i] = [(g[i][0] * g[i][1] + y[0] * y[1]) / (g[i][1] + y[1]), g[i][1] + y[1], g[i][2] + y[2]]; i = max(0, i - 1)
        else:
            i += 1
    e = [EDGES[0] - 2] + EDGES + [EDGES[-1] + 1.5]; return dict(x=[round(.5 * (p + q), 3) for p, q in zip(e, e[1:])], llr=[round(float(min(q[0], cap)), 3) for q in g for _ in range(q[2])], cap=round(cap, 2), persons=(a - .5).astype(int).tolist(), clear=(b - .5).astype(int).tolist())


D, out = sys.argv[1:]; S = pickle.load(open(D + '/dev_meta.pkl', 'rb')); g = np.array([s['group'] for s in S]); Z = np.array([s['Z'] for s in S]); c = json.load(open(D + '/calib.json'))['i4_r18dist']; avg = .5 * n6curve(Z, v25_scores(D, 'dev', S)) + .5 * (c[0] * np.load(D + '/i4_r18dist_dev.npz')['s1'][:, 0] + c[1]); near = Z < 450
J = dict(source="eval/n20/fit_avg.py: N20's DEV outside data only (RailGoerl24 crossing and moving clips, OSDaR23 7 and 18, clear ride background of frames 0-449)", net=c, limit=2.0, near=fit(avg[(g == 'real') & near], avg[(g == 'clear') & near]), far=fit(avg[(g == 'real') & ~near], avg[(g == 'clear') & ~near]))
json.dump(J, open(out, 'w'), indent=1); print(json.dumps(J, indent=1))
