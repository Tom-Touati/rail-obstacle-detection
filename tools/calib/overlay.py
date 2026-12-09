#!/usr/bin/env python3
"""Draw the calibration on a few frames: distance ticks across the own track and the projected rails.

    python tools/calib/overlay.py [frame indices...]     # -> tools/calib/overlays/*.jpg

Uses calibration.json only. The ground plane is the plane of the rail tops; a point at depth Z (m, along the
track from the camera) and lateral X (m, positive right) maps to
    v = v_h + F / Z,     u = u_vp + f * X / Z = u_vp + (X / h) * (v - v_h)
with F = f*h from calibration.json, h the camera height and (u_vp, v_h) the rail vanishing point, in the image
after undoing the camera roll about (u_vp, v_h). Ticks are drawn 2 m either side of the track centre line, the
yellow lines are the rail-head centre lines. Tick ranges are from the camera; the GNSS antenna offset is not known
and not applied.
"""
import csv
import json
import os
import sys

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.abspath(os.path.join(HERE, '..', '..'))
TICKS = (30, 40, 50, 75, 100, 150, 200, 300, 500, 1000)


def main():
    cal = json.load(open(os.path.join(HERE, 'calibration.json')))
    F = cal['f_times_h']['value']
    h = cal['h_m']['value']
    u_vp, v_h = cal['vanishing_point_px']['u'], cal['vanishing_point_px']['v']
    roll = cal['roll_deg']['value']
    c, s = np.cos(np.radians(-roll)), np.sin(np.radians(-roll))

    def img_pt(u, v):   # de-rolled -> observed image (re-apply the camera roll)
        du, dv = u - u_vp, v - v_h
        return u_vp + c * du - s * dv, v_h + s * du + c * dv
    with open(os.path.join(PKG, 'frames.csv'), newline='') as f:
        frames = {int(r['index']): os.path.join(PKG, r['file']) for r in csv.DictReader(f)}
    idxs = [int(a) for a in sys.argv[1:]] or [60, 200, 330, 420, 520, 640]
    od = os.path.join(HERE, 'overlays')
    os.makedirs(od, exist_ok=True)
    g = 1.435 / 2 + 0.036   # rail centre lines (gauge/2 + half a rail head)
    for i in idxs:
        img = cv2.imread(frames[i])
        # projected rail centre lines
        for X in (-g, g):
            v = np.arange(v_h + 6, 720)
            u = u_vp + X / h * (v - v_h)
            u, v = img_pt(u, v)
            pts = np.stack([u, v], 1).astype(np.int32).reshape(-1, 1, 2)
            cv2.polylines(img, [pts], False, (0, 255, 255), 1, cv2.LINE_AA)
        for Z in TICKS:
            v = v_h + F / Z
            if v > 719:
                continue
            ul, vl = img_pt(u_vp + (-2.0) / h * (v - v_h), v)
            ur, vr = img_pt(u_vp + 2.0 / h * (v - v_h), v)
            cv2.line(img, (int(round(ul)), int(round(vl))), (int(round(ur)), int(round(vr))), (0, 0, 255), 1, cv2.LINE_AA)
            cv2.putText(img, f'{Z} m', (int(round(ur)) + 6, int(round(vr)) + 4), cv2.FONT_HERSHEY_SIMPLEX, 0.45,
                        (0, 0, 255), 1, cv2.LINE_AA)
        cv2.drawMarker(img, (int(round(u_vp)), int(round(v_h))), (255, 0, 255), cv2.MARKER_CROSS, 16, 1)
        cv2.putText(img, f'frame {i}  F=f*h={F:.0f}  h={h:.2f} m  roll={roll:.1f} deg', (10, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.6,
                    (255, 255, 255), 2, cv2.LINE_AA)
        # also a 2x crop of the far field, where the tick spacing is tight
        crop = img[int(v_h) - 20:int(v_h) + 140, int(u_vp) - 200:int(u_vp) + 200]
        crop = cv2.resize(crop, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)
        cv2.imwrite(os.path.join(od, f'frame{i:04d}.jpg'), img, [cv2.IMWRITE_JPEG_QUALITY, 90])
        cv2.imwrite(os.path.join(od, f'frame{i:04d}_far.jpg'), crop, [cv2.IMWRITE_JPEG_QUALITY, 90])
    print('wrote', od)


if __name__ == '__main__':
    main()
