"""N10: per-frame numbers of the FAR windows (video persons, pasted persons, clear places; none of the ride's persons): gate score of each of the
10 crops, and whether the whole-frame person map shows a person blob there.   python eval/n10/outside.py <dir with far_meta.json, maps/> """
import json, os, sys
import cv2
import numpy as np
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')); sys.path.insert(0, os.path.join(ROOT, 'solution_v25'))
import params as P, crop25  # noqa: E402
from camera import FrameView  # noqa: E402
D = sys.argv[1]; W = json.load(open(D + '/far_meta.json')); C = np.load(D + '/maps/crop.npy', mmap_mode='r'); H = np.load(D + '/maps/whole.npy', mmap_mode='r'); out = []
for i, w in enumerate(W):
    if w['split'] == 'report': continue
    dt = .1 if 'ride' not in w['name'] and w['kind'] != 'object' and '/person' in w['name'] else .2
    s = []
    for k in range(10):
        Z = w['Z']; hp = crop25.HK / Z; g = crop25.gate(Z, FrameView.row_tol); s.append(float(crop25.boxmean(np.asarray(C[i, k, 0], np.float32), hp)[g].max()))
    m = np.asarray(H[i, 0, 0], np.float32); blob = 0.0
    n, cc, st, ce = cv2.connectedComponentsWithStats((m >= .4).astype(np.uint8), 8); tv, tu = FrameView.row_tol(Z), P.CORRIDOR_HALF_M * P.F_PX / Z
    for j in range(1, n):
        x, y, bw, bh, a = st[j]; foot = y + bh - 1
        if bh >= 3 and .25 <= bh / hp <= 2 and abs(foot - crop25.FY) <= tv and abs(ce[j][0] - crop25.FX) <= tu: blob = 1.0
    out.append(dict(w, hp=hp, s=s, whole=blob))
json.dump(out, open(D + '/outside.json', 'w'))
E = [.003, .01, .03, .1, .3]; T = [(0, 13), (13, 18), (18, 24), (24, 60)]
h = lambda v: np.bincount(np.searchsorted(E, v), minlength=len(E) + 1)
for sp in ('dev', 'check'):
    print(sp, 'clear places, share of frames per score step', (h(np.concatenate([o['s'] for o in out if o['split'] == sp and o['kind'] == 'clear'])) / (10 * sum(o['split'] == sp and o['kind'] == 'clear' for o in out))).round(3))
    print(sp, 'objects', (h(np.concatenate([o['s'] for o in out if o['split'] == sp and o['kind'] == 'object'])) / 150).round(3))
    for lo, hi in T:
        q = [o for o in out if o['split'] == sp and o['kind'] == 'person' and lo <= o['hp'] < hi]; x = np.concatenate([o['s'] for o in q])
        print(sp, f'persons {lo}-{hi} px n={len(q)}', (h(x) / len(x)).round(3), 'whole frame sees', round(np.mean([o['whole'] for o in q]), 2), 'lag-1 corr of log score within all', round(np.corrcoef(np.log(np.array([o['s'][:-1] for o in q]).ravel() + 1e-4), np.log(np.array([o['s'][1:] for o in q]).ravel() + 1e-4))[0, 1], 2), 'lag-5', round(np.corrcoef(np.log(np.array([o['s'][:-5] for o in q]).ravel() + 1e-4), np.log(np.array([o['s'][5:] for o in q]).ravel() + 1e-4))[0, 1], 2))
    q = [o for o in out if o['split'] == sp and o['kind'] == 'clear']; print(sp, 'clear whole frame sees', np.mean([o['whole'] for o in q]), 'lag1', np.corrcoef(np.log(np.array([o['s'][:-1] for o in q]).ravel() + 1e-4), np.log(np.array([o['s'][1:] for o in q]).ravel() + 1e-4))[0, 1].round(2), 'lag5', np.corrcoef(np.log(np.array([o['s'][:-5] for o in q]).ravel() + 1e-4), np.log(np.array([o['s'][5:] for o in q]).ravel() + 1e-4))[0, 1].round(2))
