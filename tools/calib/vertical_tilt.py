#!/usr/bin/env python3
"""Camera roll w.r.t. gravity from near-vertical line segments (fence posts, poles, lamp posts).

    python tools/calib/vertical_tilt.py   -> prints the median tilt; out/vertical_tilt.json

With a camera that is level in pitch and yaw to within ~0.5 deg (see calibration.json), a plumb line images as
a vertical line to within ~0.5 deg * (distance from the principal point)/f ~ a few hundredths of a degree near the
image centre, so the median tilt of long near-vertical segments measures roll directly.
Tilt sign: + = the top of a vertical structure leans right in the image (camera rolled counter-clockwise,
as seen from behind).
"""
import csv
import json
import os

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.abspath(os.path.join(HERE, '..', '..'))


def main():
    with open(os.path.join(PKG, 'frames.csv'), newline='') as f:
        frames = [os.path.join(PKG, r['file']) for r in csv.DictReader(f)]
    lsd = cv2.createLineSegmentDetector()
    ang, wts, xs, fr = [], [], [], []
    for i in range(0, len(frames), 3):
        g = cv2.imread(frames[i], cv2.IMREAD_GRAYSCALE)
        lines = lsd.detect(g)[0]
        if lines is None:
            continue
        for x1, y1, x2, y2 in lines.reshape(-1, 4):
            L = np.hypot(x2 - x1, y2 - y1)
            if L < 40:
                continue
            if y2 < y1:
                x1, y1, x2, y2 = x2, y2, x1, y1
            a = np.degrees(np.arctan2(x1 - x2, y2 - y1))   # + = top leans right
            if abs(a) < 5:
                ang.append(a); wts.append(L); xs.append(0.5 * (x1 + x2)); fr.append(i)
    ang, wts, xs = np.array(ang), np.array(wts), np.array(xs)
    fr = np.array(fr)
    o = np.argsort(ang)
    cw = np.cumsum(wts[o])
    med = float(ang[o][np.searchsorted(cw, cw[-1] / 2)])
    # per-frame medians, for a spread estimate
    pf = [np.median(ang[fr == i]) for i in np.unique(fr) if np.sum(fr == i) >= 5]
    res = {'n_segments': int(len(ang)), 'weighted_median_tilt_deg': med,
           'per_frame_median_sd_deg': float(np.std(pf)), 'n_frames': len(pf),
           'sd_of_mean_deg': float(np.std(pf) / np.sqrt(len(pf) / 5)),
           'left_half': float(np.median(ang[xs < 640])), 'right_half': float(np.median(ang[xs >= 640]))}
    print(res)
    json.dump(res, open(os.path.join(HERE, 'out', 'vertical_tilt.json'), 'w'), indent=1)


if __name__ == '__main__':
    main()
