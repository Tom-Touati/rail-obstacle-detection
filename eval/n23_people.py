"""N23 report-only: foot rows of the ride's two persons against the row expected at their radar distance, for each horizon, and how often the foot row
picks the right radar echo. Person blobs from the stored segmentation; right-hand blob = near person, left-hand = far person."""
import os, sys
import numpy as np
from PIL import Image
import cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
PKG = sys.argv[1]
from n23_base import FR
from n23_score import B, N, OUT, odo
S = dict(near=1141.96, far=1166.45, tripod=1221.92, switch2=1091.49, switch1=932.86); F, f = 10994., 4655.
runs = {'A INS (v25)': None, 'B image': 'Bfull', 'S image + slope': 'Sfull'}; H = {}
for n, t in runs.items():
    if t is None: H[n] = lambda i, Z: B[i, 2]
    else:
        z = np.load(os.path.join(OUT, f'run_{t}.npz')); o = np.argsort(z['Z']); zz, hh = z['Z'][o], z['H'][:, o]; H[n] = lambda i, Z, zz=zz, hh=hh: np.interp(Z, zz, hh[i])
P_ = []
for i in range(330, N):
    if 1141.96 - odo[i] < 25: break
    lab = np.array(Image.open(os.path.join(PKG, 'tools', 'rails', 'seg_m2f', 'labels', os.path.splitext(os.path.basename(FR[i][2]))[0] + '.png')))
    n, cc, st, ce = cv2.connectedComponentsWithStats(np.isin(lab, (19, 20, 21, 22)).astype(np.uint8), 8); hp = f * 1.7 / (1150 - odo[i])
    b = sorted([(ce[k][0], st[k][1] + st[k][3] - 1, st[k][3]) for k in range(1, n) if .7 * hp < st[k][3] < 1.35 * hp and abs(ce[k][0] - 660) < 2.2 * f / (1150 - odo[i]) + 8])
    if len(b) == 2 and b[1][1] >= b[0][1] - 1 and b[1][1] < 718:
        P_ += [(i, 'far', b[0][1] + .5, b[0][0]), (i, 'near', b[1][1] + .5, b[1][0])]
np.save(os.path.join(OUT, 'people.npy'), np.array([(a, 0 if w == 'near' else 1, v, u) for a, w, v, u in P_]))
print('frames with both bodies apart:', len(P_) // 2)
for lo, hi in ((25, 85), (85, 150), (150, 285), (85, 285), (285, 500)):
    print(f'--- {lo}-{hi} m')
    for n in runs:
        e, m, ok, k = [], [], 0, 0
        for i, w, v, u in P_:
            Z = S[w] - odo[i]
            if not lo <= Z < hi: continue
            r = v - H[n](i, Z) - F / Z; e.append(r); k += 1
            zs = np.linspace(20, 1000, 4000); rows = np.array([H[n](i, q) for q in (Z,)])  # local horizon is enough for the metres
            m.append(F / max(v - H[n](i, Z), 1) - Z)
            c = {q: abs(v - H[n](i, s - odo[i]) - F / (s - odo[i])) for q, s in S.items() if s - odo[i] > 15}; ok += min(c, key=c.get) == w
        if k: e = np.array(e); print(f'{n:18s} n {k:3d} foot lower than expected: median {np.median(e):+.1f} rows, sd {e.std():.1f}; distance error median {np.median(m):+.1f} m; nearest echo right {100 * ok / k:.0f} %')
