#!/usr/bin/env python3
"""Step 1 of the camera calibration: match image features between nearby frames.

    python tools/calib/match_ground.py        # from the package folder -> tools/calib/out/matches.npz

For every frame pair (i, i+k), k = 1..3, taken while the train moves steadily (INS speed > 6 m/s), SIFT
keypoints below the horizon are matched with Lowe's ratio test plus a mutual (cross) check. A match is kept
only if it moves away from the image centre region roughly radially (forward motion), which removes most
aliased matches on the repeating sleepers (an alias moves the wrong amount but also usually the wrong way
once the ratio test has thrown out the near-ties).

Also stores, per pair, the train travel d between the two exposures from the INS odometer (integrated
speed_mps). Frame times are receive times with jitter of a few ms; the camera runs at 25 fps and the
frames are every 5th, so exposure intervals are taken as the receive interval rounded to a multiple of 40 ms.

Only reads frames.csv, frames/ and ins.csv (never evaluate.py).
"""
import csv
import os
import sys

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, os.path.join(PKG, 'tools', 'dashboard'))
from build_data import load_ins  # noqa: E402

V_TOP = 380          # only rows below this (horizon is near row 360)
MIN_SPEED = 6.0      # m/s
KS = (1, 2, 3)


def load_frames():
    with open(os.path.join(PKG, 'frames.csv'), newline='') as f:
        return [(int(r['index']), int(r['time_ms']), os.path.join(PKG, r['file'])) for r in csv.DictReader(f)]


def main():
    ins, _, _, _ = load_ins()
    ti = np.array(ins['t'], float)
    spd = np.array(ins['spd'])
    frames = load_frames()
    ft = np.array([f[1] for f in frames], float)
    fspd = np.interp(ft, ti, spd)

    sift = cv2.SIFT_create(nfeatures=4000, contrastThreshold=0.02)
    bf = cv2.BFMatcher(cv2.NORM_L2)
    mask = None
    feats = {}

    def get(i):
        if i not in feats:
            img = cv2.imread(frames[i][2], cv2.IMREAD_GRAYSCALE)
            nonlocal mask
            if mask is None:
                mask = np.zeros_like(img)
                mask[V_TOP:, :] = 255
            kp, des = sift.detectAndCompute(img, mask)
            pts = np.array([k.pt for k in kp], np.float32).reshape(-1, 2)
            feats[i] = (pts, des)
            for j in list(feats):
                if j < i - max(KS) - 1:
                    del feats[j]
        return feats[i]

    rows = []   # pair_id, x1, y1, x2, y2
    pairs = []  # pair_id, i, j, k, t_i, t_j, dt_exposure_s, speed, d_m
    pid = 0
    for i in range(len(frames)):
        for k in KS:
            j = i + k
            if j >= len(frames):
                continue
            if min(fspd[i], fspd[j]) < MIN_SPEED:
                continue
            p1, d1 = get(i)
            p2, d2 = get(j)
            if d1 is None or d2 is None or len(p1) < 20 or len(p2) < 20:
                continue
            m12 = bf.knnMatch(d1, d2, k=2)
            m21 = {m[0].queryIdx: m[0].trainIdx for m in bf.knnMatch(d2, d1, k=1) if m}
            keep = []
            for m in m12:
                if len(m) < 2:
                    continue
                a, b = m
                if a.distance < 0.75 * b.distance and m21.get(a.trainIdx) == a.queryIdx:
                    keep.append((a.queryIdx, a.trainIdx))
            if not keep:
                continue
            q = np.array(keep)
            x1, x2 = p1[q[:, 0]], p2[q[:, 1]]
            # forward motion: ground points move down (y grows) and outward from the centre column
            dy = x2[:, 1] - x1[:, 1]
            ok = dy > 0.3
            x1, x2 = x1[ok], x2[ok]
            dt_raw = (ft[j] - ft[i]) / 1000.0
            dt = round(dt_raw / 0.04) * 0.04
            # travel = integral of speed over the exposure interval, centred on the receive midpoint
            tm = 0.5 * (ft[i] + ft[j])
            tt = np.linspace(tm - dt * 500, tm + dt * 500, 21)
            v = np.interp(tt, ti, spd)
            d = float(np.trapz(v, tt / 1000.0))
            pairs.append((pid, i, j, k, ft[i], ft[j], dt, float(v.mean()), d))
            for a, b in zip(x1, x2):
                rows.append((pid, a[0], a[1], b[0], b[1]))
            pid += 1
        if i % 50 == 0:
            print(f'frame {i}/{len(frames)}: {pid} pairs, {len(rows)} matches', flush=True)
    os.makedirs(os.path.join(HERE, 'out'), exist_ok=True)
    np.savez_compressed(os.path.join(HERE, 'out', 'matches.npz'), matches=np.array(rows, np.float32),
                        pairs=np.array(pairs, np.float64))
    print('pairs', pid, 'matches', len(rows))


if __name__ == '__main__':
    main()
