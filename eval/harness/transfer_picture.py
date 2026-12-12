"""Step 11 picture of the transfer table: per person (the ride's two workers and external far persons) one strip per rung, coloured by what supplies
the name 'person' in each picture (as explain11_picture.py), with two enlarged crops; below, the bicycle lying on a switch with the class of its radar row.
    HARNESS_SET=real HARNESS_DATA=dir X11_OUT=dir python transfer_picture.py OUT.jpg [RUNG=label ...]
External rows: X11_OUT/x/<rung>/<package>.json (quickx.py); ride rows: X11_OUT/<RIDE[rung]>.json (explain11.py). Thresholds: quickx.THR.
The external radar is SIMULATED; 'sim' = downscaled pictures, 'real' = the source's own pixels."""
import json, os, sys

import cv2
import numpy as np

from common import *
import explain11 as X
import quickx as Q
from explain11_picture import COL, source

RUNGS = [('v16', 'v16'), ('v29_s9og', 'far crop alone'), ('v29_s9ogb', '+ order rule'), ('v29_s9ogbh', '+ hold'), ('v29_s10bh', '+ switch class'), ('v29_s11q', 'far crop + ownership in metres')]
RIDE = {'v16': 'L0_v16', 'v29_s9og': 'L3_far_crop', 'v29_s9ogb': 'L4_order', 'v29_s9ogbh': 'L5_hold', 'v29_s10bh': 'L6_switch', 'v29_s11m': 'M_A_ride', 'v29_s11q': 'Q_ride'}
SEQ = [('ride', 'person_near', 'ride: near worker (hi-vis)'), ('ride', 'person_far', 'ride: far worker (hi-vis)'), ('x_rg05a_B', None, 'RailGoerl24 walk 05a, sim'), ('x_rg05c_B', None, 'walk 05c, sim'), ('x_rg60_B', None, 'walk 60, sim'), ('x_rgs29_B', None, 'standing 29, sim / real'), ('x_rg05a_A', None, 'walk 05a, real size')]
Z0, Z1, X0, XW, LH, W = 900.0, 100.0, 250, 880, 15, 1500
xs = lambda z: int(X0 + (Z0 - z) / (Z0 - Z1) * XW)


def crop(pk, o, zt, vh, ff, u0):
    i = min(range(len(pk['frames'])), key=lambda i: abs((dist(pk, o, pk['frames'][i]) or 1e9) - zt)); z = dist(pk, o, pk['frames'][i]); g = cv2.imread(pk['frames'][i]['img']); v = int(vh + ff / z); u = int(u0)
    c = cv2.resize(g[max(0, v - 30):v + 10, u - 22:u + 22], (176, 160), interpolation=cv2.INTER_CUBIC); cv2.putText(c, f'{z:.0f} m', (4, 14), 0, 0.45, (0, 255, 255), 1, cv2.LINE_AA); return c


if __name__ == '__main__':
    out = sys.argv[1]; rungs = [tuple(a.split('=', 1)) for a in sys.argv[2:]] or RUNGS; blocks = []
    for pn, on_, title in SEQ:
        pk = package(pn); o = next(x for x in pk['objects'] if x['name'] == on_) if on_ else pk['objects'][0]; g = pk.get('geometry', {}); H = 22 + len(rungs) * (LH + 3) + 6; im = np.full((max(H, 170), W, 3), 255, np.uint8)
        cv2.putText(im, title, (6, 15), 0, 0.5, (0, 0, 0), 1, cv2.LINE_AA); y = 22
        for z in range(900, 99, -100): cv2.putText(im, str(z), (xs(z) - 10, 15), 0, 0.38, (90, 90, 90), 1, cv2.LINE_AA)
        for v, label in rungs:
            p = os.path.join(X.OUT, RIDE[v] + '.json') if pn == 'ride' else os.path.join(Q.XO, v, pn + '.json'); cv2.putText(im, label, (14, y + 12), 0, 0.4, (0, 0, 0), 1, cv2.LINE_AA)
            if not os.path.exists(p): cv2.putText(im, 'not run', (X0, y + 12), 0, 0.4, (0, 0, 200), 1, cv2.LINE_AA); y += LH + 3; continue
            R = json.load(open(p, encoding='utf-8')); R = R['rows']['ride'] if pn == 'ride' else R; thr = X.metrics(RIDE[v])['thr'][1] if pn == 'ride' else Q.THR.get(v, 0.30)
            for i, rows in enumerate(R):
                z = dist(pk, o, pk['frames'][i])
                if z is None or not Z1 <= z <= Z0: continue
                rr = [r for r in rows if abs(r['range_m'] - z) <= TOL(z)]; r = max(rr, key=lambda x: x['confidence']) if rr else None; cv2.rectangle(im, (xs(z), y), (xs(z) + 2, y + LH), COL[source(r, thr)], -1)
            y += LH + 3
        vh, ff, u0 = (355.3, 10994.0, 670) if pn == 'ride' else (g['V_H'], g['F_FOOT'], g['U_VP'])
        for k, zt in enumerate((600, 400)):
            try: c = crop(pk, o, zt, vh, ff, u0); im[5:165, X0 + XW + 12 + k * 180:X0 + XW + 188 + k * 180] = c
            except Exception: pass
        blocks.append(im)
    # the bicycle lying on a switch: the class of the radar row on it, per picture
    pn = 'x_rg13_B'; pk = package(pn); o = pk['objects'][0]; g = pk['geometry']; im = np.full((170, W, 3), 255, np.uint8); y = 22; C2 = {'switch': (40, 40, 220), 'bicycle': (90, 170, 60), 'person': (200, 110, 30)}
    cv2.putText(im, "A bicycle lying on a switch (drive 13, sim): class of the RADAR row on the bicycle; red = 'switch' (silenced), green = 'bicycle', grey = unnamed", (6, 15), 0, 0.45, (0, 0, 0), 1, cv2.LINE_AA)
    for v, label in (('v29_s9ogbh', 'without switch class'), ('v29_s10bh', 'switch class'), ('v29_s11s', 'switch class, any camera evidence keeps the echo')):
        p = os.path.join(Q.XO, v, pn + '.json'); cv2.putText(im, label, (14, y + 12), 0, 0.4, (0, 0, 0), 1, cv2.LINE_AA)
        if os.path.exists(p):
            for i, rows in enumerate(json.load(open(p, encoding='utf-8'))):
                z = dist(pk, o, pk['frames'][i]); rr = [r for r in rows if z and z > 0 and r['id'][0] == 'r' and abs(r['range_m'] - z) <= TOL(z)]
                if rr and Z1 <= z <= Z0: r = max(rr, key=lambda x: x['confidence']); cv2.rectangle(im, (xs(z), y), (xs(z) + 3, y + LH), C2.get(r['class'], (200, 200, 200)), -1)
        else: cv2.putText(im, 'not run', (X0, y + 12), 0, 0.4, (0, 0, 200), 1, cv2.LINE_AA)
        y += LH + 3
    for k, zt in enumerate((300, 100)):
        i = min(range(len(pk['frames'])), key=lambda i: abs((dist(pk, o, pk['frames'][i]) or 1e9) - zt)); z = dist(pk, o, pk['frames'][i]); f = cv2.imread(pk['frames'][i]['img']); v = int(g['V_H'] + g['F_FOOT'] / z); u = int(g['U_VP']); h = 30 if zt == 300 else 80
        c = cv2.resize(f[max(0, v - h):v + h // 2, u - h:u + h], (176, 132), interpolation=cv2.INTER_CUBIC); cv2.putText(c, f'{z:.0f} m', (4, 14), 0, 0.45, (0, 255, 255), 1, cv2.LINE_AA); im[30:162, X0 + XW + 12 + k * 180:X0 + XW + 188 + k * 180] = c
    blocks.append(im); leg = np.full((34, W, 3), 255, np.uint8); x0 = 14
    for k, t in (('label', 'whole-frame person label'), ('crop', 'far crop body'), ('hold', 'hold'), ('memory', 'memory'), ('clip', 'CLIP'), ('other', "row there, not named 'person' at the threshold")):
        cv2.rectangle(leg, (x0, 8), (x0 + 16, 24), COL[k], -1); cv2.rectangle(leg, (x0, 8), (x0 + 16, 24), (0, 0, 0), 1); cv2.putText(leg, t, (x0 + 22, 22), 0, 0.45, (0, 0, 0), 1, cv2.LINE_AA); x0 += 60 + 9 * len(t)
    cv2.imwrite(out, np.vstack([leg] + blocks), [cv2.IMWRITE_JPEG_QUALITY, 90]); print(out)
