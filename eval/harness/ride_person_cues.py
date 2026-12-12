"""Where each cue first says 'person' for the ride's two workers (breakdown for ride_person_metric.py).   HARNESS_SET=real python ride_person_cues.py VARIANT...
  segmenter   person-labelled pixels (Mapillary classes 19-22) of the stored masks in a box around where the worker stands (+-0.6 m across, 0.3 m
              below the foot to 2.2 m above); both mask sets: the solution's own pass (package 'lab') and the 'band' pass the step variants use.
              Height of the labelled blob in rows; the solution trusts the label from MIN_PERSON_PX_FOR_ID = 14 rows.
  radar       a raw radar detection within max(5 m, 3 %) of the worker (newest report at or before the picture)
  rows        per variant: the most confident row on the worker: any row, row with radar, named 'person', and its confidence; for step-7/8 rows
              'class_conf' of rows not yet 'person' = CLIP's best class probability (an upper bound of its person probability; the person
              probability itself is not stored in the rows)
First lasting range = first picture from which 90 % of the later ones have the cue (first hit - last miss, m)."""
import os, sys

import cv2
import numpy as np

from common import *
from ride_person_metric import whole, lasting, txt
from variants import region as RG

G = dict(V_H=355.3, U_VP=670.3, F_PX=4655.0, F_FOOT=10994.0)

if __name__ == '__main__':
    pk = package('ride'); S = subset(); radar = load(pk['radar']); rt = [r['time_ms'] for r in radar]; V = {v: whole(v, 'ride', len(pk['frames'])) for v in sys.argv[1:]}
    for q in S['sequences']:
        if q['package'] != 'ride' or q['class'] != 'person': continue
        o = next(x for x in pk['objects'] if x['name'] == q['object']); a, b = q['visible'][0]; Z = []; C = {}; add = lambda k, x: C.setdefault(k, []).append(x); prof = []
        for i in range(a, b + 1):
            f = pk['frames'][i]; z = dist(pk, o, f); Z.append(z); s = G['F_PX'] / z; v = G['V_H'] + G['F_FOOT'] / z; st = os.path.splitext(os.path.basename(f['img']))[0]
            for name, lp, rp in (('own', f['lab'], f['rail']), ('band', f'{DATA}/masks/band/labels/{st}.png', f'{DATA}/masks/band/rail/{st}.png')):
                lab = cv2.imread(lp, 0); rail = cv2.imread(rp, 0)
                if lab is None: add(f'seg {name}: any person pixel', False); add(f'seg {name}: blob >= 14 rows', False); continue
                uc = RG.centre_line(rail > 127, G['V_H'], G['U_VP'], G['F_PX'] / G['F_FOOT']); u = uc[int(min(719, v))] if np.isfinite(uc[int(min(719, v))]) else G['U_VP']; u += o['lat'] * s
                y0, y1, x0, x1 = int(v - 2.2 * s), int(v + 0.3 * s) + 2, int(u - 0.6 * s) - 1, int(u + 0.6 * s) + 2; m = (lab[max(0, y0):y1, max(0, x0):x1] >= 19) & (lab[max(0, y0):y1, max(0, x0):x1] <= 22); h = int(m.any(1).sum())
                add(f'seg {name}: any person pixel', h > 0); add(f'seg {name}: blob >= 14 rows', h >= 14)
                if name == 'band': prof.append((z, h, 1.7 * s))
            k = np.searchsorted(rt, f['t'], side='right') - 1; add('radar: raw detection at the worker', k >= 0 and any(abs(d['range_m'] - z) <= TOL(z) for d in radar[k]['detections']))
            for vn, R in V.items():
                r = on(o, z, R[i], 0.0); m = max(r, key=lambda x: x['confidence']) if r else None
                add(f'{vn}: any row', m is not None); add(f'{vn}: row with radar', any('radar' in x['sources'] for x in r)); add(f'{vn}: row >= {CFG["alarm"]}', bool(m) and m['confidence'] >= CFG['alarm'])
                add(f'{vn}: best row named person (any confidence)', bool(m) and m['class'] == 'person'); add(f'{vn}: any row named person', any(x['class'] == 'person' for x in r)); add(f'{vn}: row with camera in sources', any('camera' in x['sources'] for x in r))
                if m and 'class_conf' in m and m['class'] != 'person': C.setdefault(f'{vn} cc', []).append((z, m['class_conf'], m['confidence'], m['class']))
        print(f"\n== {q['object']} (in view {Z[0]:.0f} to {Z[-1]:.0f} m; 14 rows = {1.7 * G['F_PX'] / 14:.0f} m for 1.7 m)")
        for k, fl in C.items():
            if k.endswith(' cc'): continue
            print(f'  {k:52s} {txt(lasting(fl, Z)):>22s}   first ever {next((f"{z:.0f}" for z, x in zip(Z, fl) if x), "never")} m, share of pictures {np.mean(fl):.2f}')
        print('  segmenter (band) labelled height in rows / nominal 1.7 m height in rows, by range:', ', '.join(f'{z:.0f} m {h}/{n:.0f}' for z, h, n in prof if int(z) % 20 == 0 and 300 < z < 620)[:900])
        for k, L in C.items():
            if not k.endswith(' cc'): continue
            for lo, hi in ((600, 2000), (500, 600), (450, 500), (420, 450), (400, 420), (385, 400), (300, 385), (200, 300), (0, 200)):
                x = [c for c in L if lo <= c[0] < hi]
                if x: print(f"  {k[:-3]}: rows on the worker not named person at {lo}-{hi} m: {len(x)}; CLIP best class p median {np.median([c[1] for c in x]):.2f}, max {max(c[1] for c in x):.2f}; row confidence median {np.median([c[2] for c in x]):.2f}, max {max(c[2] for c in x):.2f}")
