"""Step 11 picture: which part supplies the name 'person' on each worker, picture by picture, for every rung of the ladder; and what the camera shows there.
    HARNESS_SET=real X11_OUT=dir python explain11_picture.py OUT.jpg [RUN=label ...]      (default: the ladder of explain11.py)
One line per rung and worker, the range on the x axis (far left = 700 m, right = 300 m). A picture is coloured when the most confident row on the worker
(within max(5 m, 3 %)) is named 'person' at or above the rung's threshold at the fixed false-alarm rate (1 x):
    blue    the whole-frame segmenter's person label is on the echo in this picture (14 rows or more)
    orange  the zoomed far crop gave this echo a body in this picture
    yellow  the hold: no body in this picture, the echo had one in 40 % of the recent pictures
    green   memory: no person cue in this picture, the row's person evidence from earlier pictures is still above its bar
    purple  CLIP named the row
    light grey = a row is there but not named 'person' (or below the threshold); white = no row. The black tick is the lasting classification distance.
Below: the two workers enlarged 6 x at five ranges. The ride is development data."""
import json, os, sys

import cv2
import numpy as np

from common import *
import explain11 as X

COL = dict(label=(200, 110, 30), crop=(0, 140, 255), hold=(0, 215, 255), memory=(90, 170, 60), clip=(170, 60, 150), other=(205, 205, 205), none=(255, 255, 255))
RUNS = [('L0_v16', 'v16 (submitted)'), ('L2_own_masks', 'own whole-frame masks'), ('L3_far_crop', '+ far crop'), ('L4_order', '+ order rule'), ('L5_hold', '+ hold'), ('L6_switch', '+ switch class')]
Z0, Z1, W, LH = 700.0, 300.0, 1500, 26


def source(r, thr):
    if r is None: return 'none'
    if r['confidence'] < thr or r['class'] != 'person': return 'other'
    if r.get('_cp'): return 'clip'
    x = r.get('_x') or [0, 0, 0, 0]
    return 'label' if x[2] > 0 else 'hold' if x[0] > 0 and x[1] else 'crop' if x[0] > 0 else 'memory'


if __name__ == '__main__':
    out = sys.argv[1]; runs = [tuple(a.split('=', 1)) for a in sys.argv[2:]] or RUNS; ride = package('ride'); S = subset(); xs = lambda z: int(190 + (Z0 - z) / (Z0 - Z1) * (W - 200))
    H = 60 + len(runs) * 2 * (LH + 6) + 40; im = np.full((H, W, 3), 255, np.uint8); y = 50
    cv2.putText(im, "Which part names each worker 'person', picture by picture (range in m; tick = lasting classification distance at the fixed false-alarm rate)", (10, 22), 0, 0.55, (0, 0, 0), 1, cv2.LINE_AA)
    for z in range(700, 299, -50): cv2.putText(im, str(z), (xs(z) - 12, 42), 0, 0.42, (0, 0, 0), 1, cv2.LINE_AA)
    for name, label in runs:
        m = X.metrics(name); thr = m['thr'][1]; R = json.load(open(os.path.join(X.OUT, name + '.json'), encoding='utf-8'))['rows']['ride']
        for wn, key in (('person_near', 'near'), ('person_far', 'far')):
            q = next(q for q in S['sequences'] if q['package'] == 'ride' and q['object'] == wn); o = next(x for x in ride['objects'] if x['name'] == wn)
            cv2.putText(im, f"{label}, {key}", (6, y + 17), 0, 0.42, (0, 0, 0), 1, cv2.LINE_AA)
            for a, b in q['visible']:
                for i in range(a, b + 1):
                    z = dist(ride, o, ride['frames'][i])
                    if not Z1 <= z <= Z0: continue
                    rr = on(o, z, R[i], 0.0); r = max(rr, key=lambda x: x['confidence']) if rr else None; x0 = xs(z)
                    cv2.rectangle(im, (x0, y), (x0 + 4, y + LH), COL[source(r, thr)], -1)
            d = m[key][1]
            if d is not None and Z1 <= d <= Z0: cv2.line(im, (xs(d), y - 4), (xs(d), y + LH + 4), (0, 0, 0), 2); cv2.putText(im, f'{d:.0f}', (xs(d) - 34, y + 17), 0, 0.42, (0, 0, 0), 1, cv2.LINE_AA)
            elif d is not None: cv2.putText(im, f'{d:.0f} m', (W - 70, y + 17), 0, 0.42, (0, 0, 0), 1, cv2.LINE_AA)
            y += LH + 6
    x0 = 190
    for k, t in (('label', 'whole-frame person label'), ('crop', 'far crop body'), ('hold', 'hold'), ('memory', 'memory of earlier pictures'), ('clip', 'CLIP'), ('other', 'row, not named person')):
        cv2.rectangle(im, (x0, y + 8), (x0 + 16, y + 24), COL[k], -1); cv2.rectangle(im, (x0, y + 8), (x0 + 16, y + 24), (0, 0, 0), 1); cv2.putText(im, t, (x0 + 22, y + 22), 0, 0.45, (0, 0, 0), 1, cv2.LINE_AA); x0 += 60 + 9 * len(t)
    tiles = []; o = next(x for x in ride['objects'] if x['name'] == 'person_near')
    for zt in (650, 576, 500, 453, 400):
        i = min(range(len(ride['frames'])), key=lambda i: abs(dist(ride, o, ride['frames'][i]) - zt)); f = ride['frames'][i]; g = cv2.imread(f['img']); v = int(355.3 + 10994.0 / zt); u = 670
        c = cv2.resize(g[v - 34:v + 14, u - 25:u + 25], None, fx=6, fy=6, interpolation=cv2.INTER_CUBIC); cv2.putText(c, f'{zt} m, picture {i}', (6, 18), 0, 0.5, (0, 255, 255), 1, cv2.LINE_AA); tiles.append(c)
    strip = np.hstack(tiles); pad = np.full((strip.shape[0] + 10, W, 3), 255, np.uint8); pad[10:, :strip.shape[1]] = strip[:, :W]
    cv2.imwrite(out, np.vstack([im, pad]), [cv2.IMWRITE_JPEG_QUALITY, 90]); print(out)
