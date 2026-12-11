"""Picture of the fork detector: picture | rail mask, red lines = fork places it reports, title = the label by eye.  python switch_picture.py OUT.jpg pkg:index ..."""
import sys

import cv2
import numpy as np

from common import *

E = load(os.path.join(HERE, 'out', 'switch_eval.json'))['logs']; import switch_eval as SE; T = []
for it in sys.argv[2:]:
    p, i = it.split(':'); i = int(i); pk = package(p); fr = pk['frames'][i]; g = pk.get('geometry', dict(V_H=355.3, F_FOOT=10994.)); o, places = next((odo, pl) for k, odo, pl in E[p] if k == fr['i'])
    im = cv2.resize(cv2.imread(fr['img']), (1280, 720)); m = cv2.applyColorMap(cv2.imread(f"{DATA}/masks/band/rail/{os.path.splitext(os.path.basename(fr['img']))[0]}.png", 0), cv2.COLORMAP_VIRIDIS)
    for s in places:
        z = s - o; v = int(g['V_H'] + g['F_FOOT'] / max(z, 1))
        if 0 < v < 720:
            for x in (im, m): cv2.line(x, (300, v), (980, v), (0, 0, 255), 3)
    lab = SE.label(p, i, o); t = np.hstack([cv2.resize(im, (480, 270)), cv2.resize(m, (480, 270))]); bar = np.full((34, 960, 3), 30, np.uint8)
    ok = bool(places) == (lab in ('switch', 'crossover')); cv2.putText(bar, f"{p} #{i}: by eye {lab}; detector {'fires' if places else 'silent'} -> {'right' if ok else 'WRONG'}", (6, 24), 0, .7, (80, 220, 80) if ok else (60, 60, 240), 2); T.append(np.vstack([bar, t]))
while len(T) % 2: T.append(np.zeros_like(T[0]))
cv2.imwrite(sys.argv[1], np.vstack([np.hstack(T[k:k + 2]) for k in range(0, len(T), 2)]), [cv2.IMWRITE_JPEG_QUALITY, 80])
