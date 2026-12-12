"""Step 8.6 study: can the nearest-neighbour 'unusual' score find things that leave NO hole in the rail mask, by scanning our band?
Every picture: crops (today's construction, 2.8 m square) on our track's centre at 12 sizes (10 ... 116 px per metre, ratio 1.25), where the mask
shows our track (region.centre_line; in a merged switch part our side carried). One batched CLIP call per picture.
Bank (causal, per size bin): scan crops of EARLIER pictures of the same recording that were themselves not unusual (below the bank's running
90 % level; the first 40 are taken as they come), last 60 per bin. u = 1 - max cosine to the bank; o = CLIP's object score; name = best class
prompt with p >= 0.5.
Truth: the recording's labelled objects and persons. A scan crop is 'on' a thing when it is the nearest size to its distance; crops nearer than
1.3 x a thing's distance are left out of the negatives (a crop with its foot on the ground reaches the horizon and shows everything beyond).
    python scan8.py OUT_DIR PACKAGE...   -> OUT_DIR/scan8_<package>.json (per picture and size: u, o, name, p, on)  + printed AUC per package
    python scan8.py OUT_DIR --table      -> thresholds and what a detector 'unusual AND named in K of the last N pictures at one place' would give"""
import collections, json, os, sys

import cv2
import numpy as np

import calib8_set as S8
from common import package, load, HERE
from variants import region as R
from variants.naming import sbin

SIZES = [10 * 1.25 ** i for i in range(12)]


def run(pn, nm, T):
    pk = package(pn); g = pk['geometry']; vh, F, FF = g['V_H'], g['F_PX'], g['F_FOOT']; bank = collections.defaultdict(lambda: collections.deque(maxlen=60)); lvl = collections.defaultdict(lambda: collections.deque(maxlen=200)); out = []
    isbg = np.array([n.startswith('_') for n in nm.names])
    for f in pk['frames']:
        m = S8.mask_of(f['stem'])
        if m is None or not os.path.exists(f['img']): continue
        im = S8.read(f['img']); uc = R.centre_line(m, vh, g['U_VP'], F / FF); cr, meta = [], []
        things = [(o['name'], o['cls'], o['s'] - f['odo']) for o in pk['objects'] if o.get('frames') and o['frames'][0] <= f['i'] <= o['frames'][1] and o['s'] - f['odo'] > 1] + [('person', 'person', z) for z in (f.get('people') or [])]
        for o in pk['objects']:
            if 'z' in o and o['z'].get(str(f['i'])): things.append((o['name'], o['cls'], o['z'][str(f['i'])]))
        for s in SIZES:
            z = F / s; v = vh + FF / z
            if v > m.shape[0] - 4 or v < vh + 3: continue
            u = uc[int(v)]
            if not np.isfinite(u):
                u = next((uc[r] for r in range(int(v), min(m.shape[0], int(v) + int(3 * s) + 2)) if np.isfinite(uc[r])), np.nan)
                if not np.isfinite(u) or not R.gauge_ok(m, u, v, s, switch=True): continue
            on = [t for t in things if abs(np.log(t[2] / z)) <= np.log(1.25) / 2]; hid = any(z <= 1.3 * t[2] for t in things)
            cr.append(S8.HL.cut(im, S8.box1(u, v, s))); meta.append(dict(i=f['i'], s=round(s, 1), z=round(z, 1), on=on[0][0] if on else None, cls=on[0][1] if on else None, hid=bool(hid and not on)))
        if not cr: continue
        E = nm.encode(cr)
        for e, d in zip(E, meta):
            b = sbin(d['s']); B = bank[b]; L = 100 * T @ e; p = np.exp(L - L.max()); p /= p.sum(); k = int(p.argmax())
            d.update(o=round(float(np.log(p[~isbg].sum() + 1e-9) - np.log(p[isbg].sum() + 1e-9)), 3), name=None if isbg[k] or p[k] < 0.5 else nm.names[k], p=round(float(p[k]), 3), u=None)
            if len(B) >= 10: d['u'] = round(1 - float((np.stack(B) @ e).max()), 4)
            d['_e'] = e
        for d in meta:                                            # the bank learns after the picture is judged
            b = sbin(d['s']); e = d.pop('_e')
            if d['u'] is None or len(lvl[b]) < 40 or d['u'] <= np.quantile(lvl[b], 0.9): bank[b].append(e)
            if d['u'] is not None: lvl[b].append(d['u'])
        out += meta
    return out


def auc(a, b):
    import calib8_eval as C
    return C.auc(a, b)


if __name__ == '__main__':
    od = sys.argv[1]; os.makedirs(od, exist_ok=True)
    if sys.argv[2] != '--table':
        from variants import naming as N
        from variants.veto import SWITCH, CROSS
        nm = N.Namer(res=1.0, fast=True, extra_bg=SWITCH + CROSS)
        for pn in sys.argv[2:]:
            X = run(pn, nm, nm.T); json.dump(X, open(os.path.join(od, f'scan8_{pn}.json'), 'w', encoding='utf-8'))
    import glob
    for p in sorted(glob.glob(os.path.join(od, 'scan8_*.json'))):
        X = [d for d in json.load(open(p, encoding='utf-8')) if d['u'] is not None]; neg = [d for d in X if not d['on'] and not d['hid']]; print(os.path.basename(p), 'crops', len(X), 'negatives', len(neg), 'named', round(float(np.mean([d['name'] is not None for d in neg])), 3) if neg else None)
        for t in sorted(set(d['on'] for d in X if d['on'])):
            P = [d for d in X if d['on'] == t]; un = np.array([d['u'] for d in neg]); z = lambda d: (d['u'] - un.mean()) / un.std() + (d['o'] - np.mean([q['o'] for q in neg])) / np.std([q['o'] for q in neg])
            q90, q99 = np.quantile(un, [0.9, 0.99]) if len(un) else (0, 0)
            print(f"   {t:22s} n {len(P):3d}  AUC u {auc([d['u'] for d in P], un)}  AUC o {auc([d['o'] for d in P], [d['o'] for d in neg])}  AUC u+o {auc([z(d) for d in P], [z(d) for d in neg])}  u > 90 % of negatives: {np.mean([d['u'] > q90 for d in P]):.2f}  > 99 %: {np.mean([d['u'] > q99 for d in P]):.2f}  named {np.mean([d['name'] is not None for d in P]):.2f} right {np.mean([d['name'] == d['cls'] for d in P]):.2f}  sizes {min(d['s'] for d in P):.0f}-{max(d['s'] for d in P):.0f}")
