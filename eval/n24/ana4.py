"""combined score, added up over the approach. usage: ana4.py tag seq..."""
import sys; from ana3 import *
PLANT = {'rg11': {'plant': (35.2, .4, False)}}
def prep(tag, names):
    D = {}
    for n in names:
        G = seq(n); S = grid(G); T = truth(G); T.pop('_spread', 0); T.update(PLANT.get(n, {})); o = load(tag, n); D[n] = (G, S, T, {k: [stack(o, G, b, S, k) for b in range(3)] for k in ('corr', 'energy', 'flat')})
    return D
def zs(D, src, w):
    """scale of every shape and band from clear places"""
    P = {}
    for kind in ('corr', 'energy', 'flat'):
        for b in range(3): A = np.concatenate([D[n][3][kind][b][:, clear(D[n][1], D[n][2], w)] for n in src], 1); P[kind, b] = scale(A[:, np.isfinite(A).all(0)])
    return P
def comb(K, P, b, mode):
    z = lambda kind: (K[kind][b] - P[kind, b][0][:, None]) / P[kind, b][1][:, None]
    if mode in ('corr', 'energy', 'flat'): return z(mode)
    if mode == 'e+f': return (z('energy') + z('flat')) / 2
    if mode == 'c+f': return (z('corr') + z('flat')) / 2
    if mode == 'min': return np.minimum(z('energy'), z('flat'))
    if mode == 'clip': return np.clip(z('energy'), -1, 4) / 2 + np.clip(z('flat'), -1, 4) / 2
def total(D, P, n, upto, mode, idx):
    """mean over the bands passed so far (far to near), strongest shape"""
    v = np.array([comb(D[n][3], P, b, mode) for b in range(2, upto - 1, -1)]); m = np.isfinite(v).all(0); return np.where(m, v.mean(0), np.nan)[idx].max(0)
def report(D, P, src, w, upto, mode, idx, ex=REP, show=True, smooth=0):
    tt = {n: total(D, P, n, upto, mode, idx) for n in D}
    c = np.concatenate([wmax(tt[n], D[n][1], w, clear(D[n][1], D[n][2], w)) for n in src]); t = np.percentile(c, 99); out = []; hit = tot = 0
    for n in D:
        G, S, T, K = D[n]
        for q, (p, la, h) in T.items():
            if q in ex or q == 'C_ground': continue
            k = abs(S - p) <= w; v = tt[n]
            if np.isfinite(v[k]).any():
                y = np.nanmax(v[k]); out.append('%s%s %.1f@%+.1f' % ('*' if y > t else ' ', q[:12], y, S[k][np.nanargmax(v[k])] - p))
                if h: hit += y > t; tot += 1
    return hit, tot, len(c), np.percentile(c, 95), t, c.max(), ';'.join(out)
if __name__ == '__main__':
    tag = sys.argv[1]; names = sys.argv[2:]; D = prep(tag, names); ride = not names[0].startswith('rg'); w = 5. if ride else 1.; src = ['ride'] if ride else names; P = zs(D, src, w)
    for u in (2, 1, 0):
        for mode in ('corr', 'energy', 'flat', 'e+f', 'c+f', 'min', 'clip'):
            for lab, idx in (('full', [0]), ('no thin', list(range(7))), ('all', list(range(12)))): r = report(D, P, src, w, u, mode, idx); print('from far to %s m' % D[names[0]][0].bands[u][0], '%-7s%-8s' % (mode, lab), '%d/%d n %d 95/99/max %.1f %.1f %.1f | %s' % r)
