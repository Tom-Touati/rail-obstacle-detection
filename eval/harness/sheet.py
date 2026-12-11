"""Contact sheet for labelling by eye: pictures of one recording with distance ticks (metres of that camera) and the odometer.
    python sheet.py PACKAGE OUT.jpg [step] [first] [last]"""
import sys

import cv2
import numpy as np

from common import *

pk = package(sys.argv[1]); st = int(sys.argv[3]) if len(sys.argv) > 3 else 6; a = int(sys.argv[4]) if len(sys.argv) > 4 else 0; b = int(sys.argv[5]) if len(sys.argv) > 5 else len(pk['frames']) - 1
g = pk.get('geometry', dict(V_H=355.3, F_FOOT=10994., U_VP=670.3)); T = []
for n in range(a, b + 1, st):
    fr = pk['frames'][n]; im = cv2.imread(fr['img']); im = cv2.resize(im, (1280, 720)) if im.shape[1] != 1280 else im
    ticks = (10, 15, 20, 30, 40, 60, 80) if 'geometry' in pk else (40, 60, 80, 100, 150, 200, 300)
    for z in ticks:
        v = int(g['V_H'] + g['F_FOOT'] / z)
        if v < 720: cv2.line(im, (0, v), (60, v), (0, 255, 255), 2); cv2.putText(im, str(z), (64, v + 6), 0, .8, (0, 255, 255), 2)
    cv2.putText(im, f"{sys.argv[1]} #{n} odo {fr['odo']:.1f}", (10, 60), 0, 2.0, (0, 0, 255), 5); T.append(cv2.resize(im, (int(os.environ.get('TILE', 640)), int(os.environ.get('TILE', 640)) * 9 // 16)))
C = int(os.environ.get('COLS', 3))
while len(T) % C: T.append(np.zeros_like(T[0]))
cv2.imwrite(sys.argv[2], np.vstack([np.hstack(T[i:i + C]) for i in range(0, len(T), C)]), [cv2.IMWRITE_JPEG_QUALITY, 70])
