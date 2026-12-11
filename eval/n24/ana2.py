"""shape scores as 'how many spreads above clear ground' (per distance band and shape), several ways to combine them. usage: ana2.py tag seq..."""
import sys, pickle, warnings, json, numpy as np
from data import *; from ana import seq, truth
warnings.filterwarnings('ignore')
def load(tag, n): return pickle.load(open(f"{SC}/{tag}/{n.replace(':', '_')}.pkl", 'rb'))
def grid(G): return np.arange(np.floor(G.odo.min() / G.ds) * G.ds, G.odo.max() + G.hi + G.ds, G.ds)
def stack(o, G, b, S, upto=None):
    """mean over pairs of standing - flat, per shape; n pairs"""
    ns = len(C.SHAPES); t = np.zeros((ns, len(S))); n = np.zeros((ns, len(S)))
    for x in o:
        if x['b'] != b or x['sc'] is None: continue
        i = np.round((x['S'] - S[0]) / G.ds).astype(int); s = C.at(x['sc'][:, 0]) - C.at(x['sc'][:, 1]); g = np.isfinite(s); t[:, i] += np.where(g, s, 0); n[:, i] += g
    return np.where(n >= 3, t / np.maximum(n, 1), np.nan), n
def clear(S, T, w, r=None):
    ok = np.ones(len(S), bool)
    for m, v in T.items():
        if m != 'C_ground' and m[0] != '_': ok &= ~((S > v[0] - 3 * w) & (S < v[0] + 6 * w))
    return ok
SW = {'rg11': [(2, 60)]}
if __name__ == '__main__':
    tag = sys.argv[1]; names = sys.argv[2:]; D = {}
    for n in names:
        G = seq(n); S = grid(G); T = truth(G); T.pop('_spread', 0); D[n] = (G, S, T, [stack(load(tag, n), G, b, S)[0] for b in range(3)])
    ride = not names[0].startswith('rg'); w = 5. if ride else 1.
    for b in range(3):
        src = ['ride'] if ride else names; A = np.concatenate([D[n][3][b][:, clear(D[n][1], D[n][2], w)] for n in src], 1); A = A[:, np.isfinite(A).all(0)]
        m = np.median(A, 1); sd = np.percentile(A, 90, 1) - m; Z = (A - m[:, None]) / sd[:, None]
        for lab, idx in (('full', [0]), ('wide', [1]), ('thirds', range(2, 7)), ('thin', range(7, 12)), ('all', range(12)), ('full+thirds', [0, 2, 3, 4, 5, 6])):
            idx = list(idx); c = Z[idx].max(0); t = np.percentile(c, 99); out = []
            for n in names:
                G, S, T, K = D[n]; v = ((K[b] - m[:, None]) / sd[:, None])[idx].max(0)
                for q, (p, la, h) in T.items():
                    if ride and q in ('person_near', 'person_far', 'tripod', 'turnout_1', 'turnout_2'): continue
                    k = abs(S - p) <= w
                    if np.isfinite(v[k]).any(): out.append('%s%s %.1f@%+.1f' % ('*' if np.nanmax(v[k]) > t else ' ', q[:14], np.nanmax(v[k]), S[k][np.nanargmax(v[k])] - p))
            print(D[names[0]][0].bands[b], '%-11s' % lab, 'clear n %d 95/99/max %.1f %.1f %.1f |' % (len(c), np.percentile(c, 95), t, c.max()), '; '.join(out))
