"""python rail_follow_fig.py OUT.jpg H_DIR PKG:odo[:title] ... : the picture of each package nearest to the given odometer (the switch about 40-80 m
ahead), drawn by rail_follow_draw.panel with the spans accumulated up to it (H_DIR), in a two-column grid."""
import os, sys
import cv2
import numpy as np
os.environ['H_DIR'] = sys.argv[2]
import rails39 as R
import rail_follow_draw as D

P = []
for a in sys.argv[3:]:
    p = a.split(':'); pk, g, L = R.packs(p[0]); e = min(L, key=lambda e: abs(e['odo'] - float(p[1])))
    v = D.panel(p[0], e['k'], p[2] if len(p) > 2 else ''); P.append(cv2.resize(v, (960, int(v.shape[0] * 960 / v.shape[1]))))
h = max(x.shape[0] for x in P); P = [np.vstack([x, np.zeros((h - x.shape[0], 960, 3), np.uint8)]) for x in P]
if len(P) % 2: P.append(np.zeros_like(P[0]))
cv2.imwrite(sys.argv[1], np.vstack([np.hstack(P[i:i + 2]) for i in range(0, len(P), 2)]), [cv2.IMWRITE_JPEG_QUALITY, 82])
