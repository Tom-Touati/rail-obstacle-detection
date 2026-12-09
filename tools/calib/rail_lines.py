#!/usr/bin/env python3
"""Step 2 of the camera calibration: the own track's two inner rail edges as straight image lines, per frame.

    python tools/calib/rail_lines.py          # -> tools/calib/out/rail_lines.csv

The ride is on straight track (INS heading 186.2 deg +- 0.1 deg for the whole ride), so each rail edge is a
straight image line u = u0 + s * (v - 720). The sun is to the right of the track, so each rail casts a dark
shadow to its left and its head shows as a lighter strip: the LEFT edge of each rail head is a sharp
dark->bright step (positive horizontal gradient) on both rails. (The right edges are weak, and the bright->dark
step left of the right rail is a shadow edge, not the rail.) For every frame we search, around a starting guess, the line that maximises
the summed signed gradient along rows V0..V1 (exhaustive grid search, then a 0.1 px refinement).

From the two lines:  vanishing point (u_vp, v_vp) = their intersection;
                     spacing in px at row v = (s_R - s_L) * (v - v_vp)  =>  h = W / (s_R - s_L),
where W = gauge + head width = 1.435 + 0.072 m (60E1 head; 70 mm for 54E1) is the distance between the two
left head edges.
The second relation holds for a flat track bed seen by a pinhole camera with small roll and yaw, whatever f is.

Only reads frames.csv and frames/ (never evaluate.py).
"""
import csv
import os

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.abspath(os.path.join(HERE, '..', '..'))

V0, V1 = 470, 712          # rows used (well below the horizon, above the image bottom)
GUESS = {'L': (578.0, -0.285), 'R': (808.0, 0.33)}   # (u at row 720, du/dv) from frame 300 by eye; refined below
W_EDGES = 1.435 + 0.072


def line_score(g, u_bot, slope, rows):
    u = u_bot + slope * (rows - 720.0)
    u0 = np.floor(u).astype(int)
    w = u - u0
    ok = (u0 >= 0) & (u0 < g.shape[1] - 1)
    r, u0, w = rows[ok].astype(int), u0[ok], w[ok]
    return float(np.sum(g[r, u0] * (1 - w) + g[r, u0 + 1] * w))


def fit_edge(g, sign, guess, span_u=10, span_s=0.06):
    rows = np.arange(V0, V1 + 1, dtype=float)
    best = None
    for step_u, step_s, su, ss in ((1.0, 0.005, span_u, span_s), (0.2, 0.001, 1.5, 0.008), (0.05, 0.0002, 0.3, 0.0015)):
        cu, cs = (guess if best is None else best[1:])
        for ub in np.arange(cu - su, cu + su + 1e-9, step_u):
            for s in np.arange(cs - ss, cs + ss + 1e-9, step_s):
                sc = sign * line_score(g, ub, s, rows)
                if best is None or sc > best[0]:
                    best = (sc, ub, s)
    return best


def main():
    with open(os.path.join(PKG, 'frames.csv'), newline='') as f:
        frames = [(int(r['index']), int(r['time_ms']), os.path.join(PKG, r['file'])) for r in csv.DictReader(f)]
    out = []
    guess = dict(GUESS)
    for idx, t, path in frames:
        img = cv2.imread(path, cv2.IMREAD_GRAYSCALE).astype(np.float32)
        img = cv2.GaussianBlur(img, (0, 0), 1.0)
        g = cv2.Sobel(img, cv2.CV_32F, 1, 0, ksize=3)
        res = {}
        for side, sign in (('L', 1.0), ('R', 1.0)):
            sc, ub, s = fit_edge(g, sign, guess[side])
            res[side] = (ub, s, sc / (V1 - V0 + 1))
        (uL, sL, qL), (uR, sR, qR) = res['L'], res['R']
        v_vp = 720.0 + (uR - uL) / (sL - sR)
        u_vp = uL + sL * (v_vp - 720.0)
        h = W_EDGES / (sR - sL)
        out.append((idx, t, uL, sL, qL, uR, sR, qR, u_vp, v_vp, h))
        # track the edges, but pull gently back to the global guess so one bad frame cannot run away
        for side in 'LR':
            ub, s, _ = res[side]
            g0 = GUESS[side]
            guess[side] = (0.7 * ub + 0.3 * g0[0], 0.7 * s + 0.3 * g0[1])
        if idx % 50 == 0:
            print(f'{idx}: L u={uL:.1f} s={sL:.3f} q={qL:.0f}  R u={uR:.1f} s={sR:.3f} q={qR:.0f}  '
                  f'vp=({u_vp:.1f},{v_vp:.1f}) h={h:.3f}', flush=True)
    os.makedirs(os.path.join(HERE, 'out'), exist_ok=True)
    with open(os.path.join(HERE, 'out', 'rail_lines.csv'), 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['index', 'time_ms', 'uL720', 'sL', 'qL', 'uR720', 'sR', 'qR', 'u_vp', 'v_vp', 'h_gauge_m'])
        for r in out:
            w.writerow([r[0], r[1]] + [f'{x:.4f}' for x in r[2:]])


if __name__ == '__main__':
    main()
