#!/usr/bin/env python3
"""Rail vanishing point from the near rails (rows 470-712, Z ~ 30-90 m) vs the far rails (rows 395-470, Z ~ 90-270 m).

    python tools/calib/far_vp.py     -> out/far_vp.csv, out/far_vp.json

On a planar track bed both give the same point. A difference in v means the track profile bends vertically
(sag or crest) between the near and far field, which a single ground plane cannot represent.
Uses every 6th frame with good edge scores (rail_lines.py), refitting the same rail-head edges.
"""
import csv
import json
import os
import sys

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
import rail_lines as RL  # noqa: E402


def main():
    rows = list(csv.DictReader(open(os.path.join(HERE, 'out', 'rail_lines.csv'))))
    fr = list(csv.DictReader(open(os.path.join(PKG, 'frames.csv'))))
    out = []
    for i in range(0, len(fr), 6):
        r = rows[i]
        if min(float(r['qL']), float(r['qR'])) < 150:
            continue
        img = cv2.imread(os.path.join(PKG, fr[i]['file']), cv2.IMREAD_GRAYSCALE).astype(np.float32)
        g = cv2.Sobel(cv2.GaussianBlur(img, (0, 0), 1.0), cv2.CV_32F, 1, 0, ksize=3)
        vals = [i, int(fr[i]['time_ms'])]
        for V0, V1 in ((470, 712), (395, 470)):
            RL.V0, RL.V1 = V0, V1
            _, uL, sL = RL.fit_edge(g, 1.0, (float(r['uL720']), float(r['sL'])), span_u=6, span_s=0.03)
            _, uR, sR = RL.fit_edge(g, 1.0, (float(r['uR720']), float(r['sR'])), span_u=6, span_s=0.03)
            v = 720 + (uR - uL) / (sL - sR)
            vals += [uL + sL * (v - 720), v]
        out.append(vals)
    o = np.array(out, float)
    with open(os.path.join(HERE, 'out', 'far_vp.csv'), 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['index', 'time_ms', 'u_near', 'v_near', 'u_far', 'v_far'])
        for row in out:
            w.writerow([row[0], row[1]] + [f'{x:.2f}' for x in row[2:]])
    dv = o[:, 5] - o[:, 3]
    ok = np.abs(dv) < 15
    res = {'n_frames': int(ok.sum()), 'median_near': np.median(o[ok][:, 2:4], 0).round(2).tolist(),
           'median_far': np.median(o[ok][:, 4:6], 0).round(2).tolist(),
           'median_v_far_minus_near': float(np.median(dv[ok])), 'sd_v_far_minus_near': float(np.std(dv[ok])),
           'sd_v_near_frame_to_frame': float(np.std(o[ok][:, 3]))}
    print(res)
    json.dump(res, open(os.path.join(HERE, 'out', 'far_vp.json'), 'w'), indent=1)


if __name__ == '__main__':
    main()
