"""compare score definitions. usage: ana3.py tag seq..."""
import sys, pickle, warnings, numpy as np
from data import *; from ana import seq, truth; from ana2 import load, grid, clear
warnings.filterwarnings('ignore'); PCTL = 90
def pair_scores(x, kind):
    up, fl, ef, eu = (x['sc'][:, i] for i in range(4))
    if kind == 'corr': return C.at(up) - C.at(fl)
    c = np.nanmedian(ef, 1, keepdims=True)
    if kind == 'energy': return np.log((ef + c) / (eu + c))
    if kind == 'flat': return np.log((ef + c) / (2 * c))          # only 'does not fit flat'
def stack(o, G, b, S, kind, minp=3):
    ns = len(C.SHAPES); t = np.zeros((ns, len(S))); n = np.zeros((ns, len(S)))
    for x in o:
        if x['b'] != b or x['sc'] is None or x['sc'].shape[2] < 3: continue
        i = np.round((x['S'] - S[0]) / G.ds).astype(int); s = pair_scores(x, kind); g = np.isfinite(s); t[:, i] += np.where(g, s, 0); n[:, i] += g
    return np.where(n >= minp, t / np.maximum(n, 1), np.nan)
GROUPS = (('full', [0]), ('wide', [1]), ('thirds', range(2, 7)), ('thin', range(7, 12)), ('all', range(12)), ('no thin', range(7)))
REP = ('person_near', 'person_far', 'tripod', 'turnout_1', 'turnout_2')
def wmax(v, S, w, ok):
    """strongest score within +-w m of each clear place (an object also gets its best place within +-w)"""
    v = np.where(ok & np.isfinite(v), v, -np.inf); r = int(round(w / (S[1] - S[0]))); P = np.pad(v, r, constant_values=-np.inf); o = np.max([P[i:i + len(v)] for i in range(2 * r + 1)], 0); return o[np.isfinite(v)]
def scale(A): m = np.median(A, 1); return m, np.percentile(A, PCTL, 1) - m
if __name__ == '__main__':
    tag = sys.argv[1]; names = sys.argv[2:]; D = {}
    for n in names:
        G = seq(n); S = grid(G); T = truth(G); T.pop('_spread', 0); o = load(tag, n); D[n] = (G, S, T, {k: [stack(o, G, b, S, k) for b in range(3)] for k in ('corr', 'energy', 'flat')})
    ride = not names[0].startswith('rg'); w = 5. if ride else 1.
    for b in range(3):
        for kind in ('corr', 'energy', 'flat'):
            src = ['ride'] if ride else names; A = np.concatenate([D[n][3][kind][b][:, clear(D[n][1], D[n][2], w)] for n in src], 1); A = A[:, np.isfinite(A).all(0)]; m, sd = scale(A); Z = (A - m[:, None]) / sd[:, None]
            for lab, idx in GROUPS:
                idx = list(idx); c = np.concatenate([wmax(((D[n][3][kind][b] - m[:, None]) / sd[:, None])[idx].max(0), D[n][1], w, clear(D[n][1], D[n][2], w)) for n in src]); t = np.percentile(c, 99); out = []; hit = tot = 0
                for n in names:
                    G, S, T, K = D[n]; v = ((K[kind][b] - m[:, None]) / sd[:, None])[idx].max(0)
                    for q, (p, la, h) in T.items():
                        if ride and q in REP or q == 'C_ground' or not h: continue
                        k = abs(S - p) <= w
                        if np.isfinite(v[k]).any(): y = np.nanmax(v[k]); hit += y > t; tot += 1; out.append('%s%s %.1f@%+.1f' % ('*' if y > t else ' ', q[:12], y, S[k][np.nanargmax(v[k])] - p))
                print(D[names[0]][0].bands[b], '%-6s %-7s' % (kind, lab), '%d/%d' % (hit, tot), 'n %d 95/99/max %.1f %.1f %.1f |' % (len(c), np.percentile(c, 95), t, c.max()), ';'.join(out))
