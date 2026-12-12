"""Picture for the headline metric: the ride's two workers at chosen distances, with what each cue and each version says there.
    HARNESS_SET=real python ride_person_picture.py OUT.jpg "500,485,460,437,427,410,386" VARIANT... [NAME=inject_results.csv ...]
One row of tiles per worker, one tile per distance (the picture where the worker is nearest to that distance):
  left   the crop (4 m x 4 m around the worker, enlarged with cubic interpolation); the white tick marks 1.75 m at that distance
  right  the same crop with the segmenter's person pixels: red = the solution's own whole-frame pass, cyan = the band pass
  text   metres and px per metre; labelled height in rows of both passes / rows of a 1.75 m person; then per version the most confident row
         on the worker: class, confidence, and for step-9 rows the fused person evidence S, its segmenter sum and CLIP's person probability
Never reads evaluate.py."""
import os, sys

import cv2
import numpy as np

from common import *
from ride_person_metric import whole, from_csv
from variants import region as RG

G = dict(V_H=355.3, U_VP=670.3, F_PX=4655.0, F_FOOT=10994.0); T = 230

if __name__ == '__main__':
    out, D = sys.argv[1], [float(x) for x in sys.argv[2].split(',')]; pk = package('ride'); n = len(pk['frames']); V = {}
    for a in sys.argv[3:]:
        name = a.split('=')[0]; V[name] = from_csv(a.split('=', 1)[1], pk) if '=' in a else whole(name, 'ride', n)
    rows_img = []
    for o in [x for x in pk['objects'] if x['cls'] == 'person']:
        tiles = []
        for d in D:
            f = min(pk['frames'], key=lambda f: abs(dist(pk, o, f) - d)); z = dist(pk, o, f); s = G['F_PX'] / z; v = G['V_H'] + G['F_FOOT'] / z; st = os.path.splitext(os.path.basename(f['img']))[0]
            im = cv2.imread(f['img']); labs = {}
            for name, lp, rp in (('own', f['lab'] if os.path.exists(f['lab']) else f'{DATA}/masks/own/labels/{st}.png', f['rail'] if os.path.exists(f['rail']) else f'{DATA}/masks/own/rail/{st}.png'), ('band', f'{DATA}/masks/band/labels/{st}.png', f'{DATA}/masks/band/rail/{st}.png')):
                lab = cv2.imread(lp, 0); rail = cv2.imread(rp, 0); labs[name] = None if lab is None else ((lab >= 19) & (lab <= 22))
                if name == 'own' and rail is not None: uc = RG.centre_line(rail > 127, G['V_H'], G['U_VP'], G['F_PX'] / G['F_FOOT'])
            u = (uc[int(min(719, v))] if np.isfinite(uc[int(min(719, v))]) else G['U_VP']) + o['lat'] * s; side = 4.0 * s; x0, y0 = u - side / 2, v - 0.9 * s - side / 2
            M = np.float32([[T / side, 0, -x0 * T / side], [0, T / side, -y0 * T / side]]); c = cv2.warpAffine(im, M, (T, T), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE); c2 = c.copy(); hh = {}
            for name, col in (('own', (0, 0, 255)), ('band', (255, 255, 0))):
                m = labs[name]
                if m is None: hh[name] = '-'; continue
                b = m[max(0, int(v - 2.2 * s)):int(v + 0.3 * s) + 2, max(0, int(u - 0.6 * s) - 1):int(u + 0.6 * s) + 2]; hh[name] = int(b.any(1).sum())
                mm = cv2.warpAffine(m.astype(np.uint8) * 255, M, (T, T), flags=cv2.INTER_NEAREST); cs, _ = cv2.findContours(mm, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE); cv2.drawContours(c2, cs, -1, col, 1)
            k = T / side; cv2.line(c, (6, int((v - y0) * k)), (6, int((v - 1.75 * s - y0) * k)), (255, 255, 255), 1)
            txt = [f"{o['name'][7:]} {z:.0f} m, {s:.1f} px/m, pic {f['i']}", f"label rows own {hh['own']} band {hh['band']} of {1.75 * s:.0f}"]
            for vn, R in V.items():
                if R is None: txt.append(f'{vn}: not run'); continue
                r = on(o, z, R[f['i']], 0.0); m = max(r, key=lambda x: x['confidence']) if r else None
                if m is None: txt.append(f'{vn}: no row'); continue
                p9 = m.get('_p9'); txt.append(f"{vn}: {m['class'][:10]} {m['confidence']:.2f}" + (f" S{p9[0]:.1f} seg{p9[1]:.1f} clip{'-' if p9[3] is None else format(p9[3], '.2f')}" if p9 else ''))
            t = np.zeros((T + 13 * len(txt) + 6, 2 * T + 6, 3), np.uint8); t[:T, :T] = c; t[:T, T + 2:2 * T + 2] = c2
            for j, x in enumerate(txt): cv2.putText(t, x, (2, T + 12 + 13 * j), cv2.FONT_HERSHEY_SIMPLEX, 0.36, (255, 255, 255), 1, cv2.LINE_AA)
            tiles.append(t)
        rows_img.append(np.concatenate(tiles, 1))
    cv2.imwrite(out, np.concatenate(rows_img, 0), [cv2.IMWRITE_JPEG_QUALITY, 90])
