"""place scores from run.py output. usage: ana.py tag seq..."""
import sys, pickle, warnings, numpy as np
from data import *
warnings.filterwarnings('ignore')
# hand marks in RailGoerl24 (frame, column, foot row) for objects without labels
MARK = {'11': {'games on left rail': (53, 588, 381), 'cardboard on right rail': (53, 703, 419)}, '12': {'stroller at left rail': (16, 527, 588), 'bicycle': (70, 622, 595), 'wheelchair': (130, 718, 439)},
        '13': {'bicycle lying': (59, 622, 416), 'ladder standing': (104, 567, 567)}, '14': {'ladder lying': (22, 627, 602)}}
def seq(n):
    return Goerl(n[2:]) if n.startswith('rg') else Ride(n, imgdir=f'{SC}/{n[6:]}/') if n.startswith('paste:') else Ride(n)
def truth(G):
    if not G.name.startswith('rg'): return {k: (v[0], 0., bool(v[2])) for k, v in G.tr.items()}
    o = {}
    for n, (k, u, v) in MARK.get(G.rid, {}).items(): z = G.F / (v - G.vh); o[n] = (z + G.odo[k], (u - G.view(k)['line'](z)) * z / G.f, True)
    if G.rid in ('43', '46', '48', '47', '44'):
        S = []
        for k, x in enumerate(G.D['frames']):
            for q in x['B']:
                b = q['box']; z = G.F / max(b[3] - G.vh, 1)
                if 4 < z < 16 and b[3] < 700 and b[3] - b[1] < 1.2 * G.f / z: S.append((z + G.odo[k], ((b[0] + b[2]) / 2 - G.view(k)['line'](z)) * z / G.f, k))
        if S: S = np.array(S); m = np.median(S, 0); o['person lying'] = (m[0], m[1], abs(m[1]) < .8); o['_spread'] = S
    return o
def acc(o, G, shape, fn=None, minp=3, bands=(0, 1, 2)):
    """per band: S grid, mean score, number of pairs, mean flat match"""
    R = {}
    for b in bands:
        S = np.arange(np.floor(G.odo.min() / G.ds) * G.ds, G.odo.max() + G.hi + G.ds, G.ds); t = np.zeros(len(S)); n = np.zeros(len(S)); c = np.zeros(len(S))
        for x in o:
            if x['b'] != b or x['sc'] is None: continue
            i = np.round((x['S'] - S[0]) / G.ds).astype(int); up, fl = x['sc'][shape]; s = C.at(up) - C.at(fl) if fn is None else fn(x, shape); g = np.isfinite(s); np.add.at(t, i[g], s[g]); np.add.at(n, i[g], 1); np.add.at(c, i[g], fl[g])
        R[b] = (S, np.where(n >= minp, t / np.maximum(n, 1), np.nan), n, np.where(n >= minp, c / np.maximum(n, 1), np.nan))
    return R
if __name__ == '__main__':
    tag = sys.argv[1]
    for n in sys.argv[2:]:
        G = seq(n); o = pickle.load(open(f"{SC}/{tag}/{n.replace(':', '_')}.pkl", 'rb')); T = truth(G); T.pop('_spread', 0); w = 5 if not n.startswith('rg') else 1.
        for b in range(3):
            for s in range(len(C.SHAPES)):
                S, v, c, fl = acc(o, G, s)[b]; far = np.isfinite(v)
                if not far.any(): continue
                for m, (p, la, h) in T.items(): far &= ~((S > p - 3 * w) & (S < p + 5 * w))
                q = [np.nanpercentile(v[far], x) for x in (50, 95, 99, 100)] if far.any() else [np.nan] * 4
                print(n, G.bands[b], 'shape', C.SHAPES[s], 'clear n %d flat %.2f  50/95/99/max %s' % (far.sum(), np.nanmedian(fl), ' '.join('%.2f' % x for x in q)), '|', '; '.join('%s %.2f@%+.1f' % (m[:16], np.nanmax(v[abs(S - p) <= w]), S[abs(S - p) <= w][np.nanargmax(v[abs(S - p) <= w])] - p) for m, (p, la, h) in T.items() if np.isfinite(v[abs(S - p) <= w]).any()))
