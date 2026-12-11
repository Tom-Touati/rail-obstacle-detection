"""N14 outside CHECK: RailGoerl24 fixed-camera recordings, persons standing still. Only the painted-over-feet part of the error can be
read here: relative distance error from the foot row, (row of labelled foot - horizon) / (estimated row - horizon) - 1, no odometry.
    python eval/n14/railgoerl.py <main folder> median p10 ..."""
import collections, json, os, sys
import numpy as np
from PIL import Image
import cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import variants as X
M = sys.argv[1]; R = os.path.join(M, 'eval', 'external', 'railgoerl24'); STILL = ('NSZ2_40_', 'NSZ2_80_', 'NSZ40_', 'NSZ80_')
VH = {r[0]: float(r[1]) for r in (l.strip('| \n').split(' | ') for l in open(os.path.join(M, 'eval', 'out', 'railgoerl24_vp_check.md'), encoding='utf-8')) if len(r) == 4 and r[1].replace('.', '').isdigit()}


def tracks():
    by = collections.defaultdict(list)
    for t in json.load(open(os.path.join(R, 'truth.json'), encoding='utf-8')):
        if t['scenario'].startswith(STILL) and t['scenario'] in VH: by[t['scenario']].append(t)
    out = []
    for sc, L in by.items():
        live = []
        for k, t in enumerate(L):
            m = np.isin(np.array(Image.open(os.path.join(R, 'seg', 'labels', t['stem'] + '.png'))), (19, 20, 21, 22)).astype(np.uint8); _, _, st, ce = cv2.connectedComponentsWithStats(m, 8)
            for b in t['boxes']:
                if b['cls'] != 'person' or b['truncated']: continue
                x0, y0, x1, y1 = b['box']; h = y1 - y0
                if h < 14 or h < 1.5 * (x1 - x0): continue
                B = [(y + hh - 1, y, hh) for (x, y, w, hh, a), (cu, cv_) in zip(st[1:], ce[1:]) if abs(cu - (x0 + x1) / 2) < max(3, .5 * h * .6) and min(y + hh, y1) - max(y, y0) > .5 * min(hh, h)]
                c = next((c for c in live if c['k'] >= k - 2 and abs(c['x'] - (x0 + x1) / 2) < 4 and abs(c['y'] - y1) < 1.5 and abs(c['h'] - h) < .15 * h), None)
                if c is None: c = dict(sc=sc, H=[], T=[]); live.append(c)
                c.update(k=k, x=(x0 + x1) / 2, y=y1, h=h)
                if B: v, top, hh = max(B, key=lambda b: b[2]); c['H'].append((float(v), float(top), float(hh), VH[sc], 0.)); c['T'].append((y1 - 1, h, t['stem'], b['box']))
        out += [c for c in live if len(c['H']) >= 10]
    return out


if __name__ == '__main__':
    T = tracks(); print('standing persons', len(T), 'recordings', len({c['sc'] for c in T}), 'rows', sum(len(c['H']) - 9 for c in T)); X.F = 10994.
    f = np.array([(h[0] - t[0], h[1] - (t[3][1]), t[1]) for c in T for h, t in zip(c['H'], c['T'])])
    for lo, hi in ((14, 20), (20, 30), (30, 60)):
        q = f[(f[:, 2] >= lo) & (f[:, 2] < hi)]; print(f'{lo}-{hi} px n {len(q)}: foot row off {np.percentile(q[:,0],(10,50,90)).round(1)} px, share of height {np.median(q[:,0]/q[:,2]):+.2f}, head off {np.percentile(q[:,1],(10,50,90)).round(1)}')
    for nm in sys.argv[2:]:
        e = []
        for c in T:
            for k in range(10, len(c['H']) + 1): Z = X.V[nm](c['H'][:k]); dv = X.F / Z; e.append(((c['T'][k - 1][0] - VH[c['sc']]) / dv - 1, c['T'][k - 1][1], id(c)))
        e = np.array(e); print(f'{nm:12s}', ' '.join(f"{lo}-{hi}px: {100*np.median(e[m,0]):+.1f}% too far, |err|>3%: {100*np.mean(abs(e[m,0])>.03):.0f}% n{m.sum()}" for lo, hi in ((14, 20), (20, 30), (30, 60)) for m in [(e[:, 1] >= lo) & (e[:, 1] < hi)] if m.any()), f'all {100*np.mean(abs(e[:,0])>.03):.0f}%')
