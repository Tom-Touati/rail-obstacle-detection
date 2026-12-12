"""Step 5 picture: the naming crop (2 m tall thing) and the veto's narrow crop (1.3 track widths), with CLIP's best prompt for each.  python veto_picture.py OUT.jpg pkg:index:row_id ..."""
import sys

import cv2
import numpy as np

import run as R
from run import *

R.init('v29_s5cm'); V = R.VAR; N = V.namer; T = []
for it in sys.argv[2:]:
    p, i, rid = it.split(':'); i = int(i); out = R.play(p, max(0, i - 60), 61, 0); r = next(x for x in out[-1][0] if x['id'] == rid or x['id'][0] == rid[0]); rid = r['id']; P = V.P; ax = V.p.blob.ax
    img = cv2.resize(cv2.imread(pkg(p)['frames'][i]['img']), (1280, 720)); z = r['range_m'] + V.p.ego.speed() * P.FRAME_LATENCY_MS / 1000.0; v = ax.v_h + P.F_FOOT / z
    u = float(np.interp(v, np.arange(ax.H), ax.u)) + P.F_PX * float(r.get('lateral_m') or 0.0) / z; side = 1.3 * P.RAIL_BAND_W * P.F_PX / z
    tiles = []
    for box, what in ((N.box(u, v, z, P.F_PX), 'naming crop'), ((u - side / 2, v - 0.8 * side, side), 'veto crop')):
        c = N.cut(img, box); q = np.exp(100 * N.T @ N.encode([c])[0]); q /= q.sum(); k = int(np.argmax(q)); nm = N.names[k]
        nm = nm if not nm.startswith('_') else ('background: ' + (N.BACK if hasattr(N, 'BACK') else __import__('variants.naming', fromlist=['BACK']).BACK + list(__import__('variants.veto', fromlist=['SWITCH']).SWITCH))[int(nm[3:])])
        c = cv2.resize(c, (260, 260)); cv2.rectangle(c, (0, 0), (259, 40), (30, 30, 30), -1); cv2.putText(c, what, (6, 16), 0, .5, (255, 255, 255), 1); cv2.putText(c, f'{nm[:30]} {q[k]:.2f}', (6, 34), 0, .45, (0, 255, 255), 1); tiles.append(c)
    bar = np.full((24, 520, 3), 30, np.uint8); cv2.putText(bar, f'{p} #{i} {rid} at {r["range_m"]:.0f} m -> {r["class"]} {r["confidence"]}', (6, 17), 0, .5, (255, 255, 255), 1); T.append(np.vstack([bar, np.hstack(tiles)]))
cv2.imwrite(sys.argv[1], np.hstack(T) if len(T) <= 3 else np.vstack([np.hstack(T[k:k + 3]) for k in range(0, len(T) - len(T) % 3, 3)]), [cv2.IMWRITE_JPEG_QUALITY, 80])
