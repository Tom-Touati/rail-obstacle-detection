"""Option B picture: stored rail mask | what the hole search sees after hiding the other rails (variants/branch.py).  python branch_picture.py OUT.jpg pkg:index ..."""
import sys

import cv2
import numpy as np

import run as R
from run import *

R.init('v29_B'); from variants import branch as BR; T = []
for it in sys.argv[2:]:
    p, i = it.split(':'); i = int(i); R.play(p, max(0, i - 40), 41, 0); bl = R.VAR.p.blob; fr = pkg(p)['frames'][i]
    st = os.path.splitext(os.path.basename(fr['img']))[0]; rail = cv2.imread(f'{DATA}/masks/band/rail/{st}.png', 0); m, n = BR.ours_only(rail, bl.ax, R.VAR.P)
    im = cv2.resize(cv2.imread(fr['img']), (1280, 720)); c = lambda x: cv2.resize(cv2.applyColorMap(x, cv2.COLORMAP_VIRIDIS), (400, 225))
    t = np.hstack([cv2.resize(im, (400, 225)), c(rail), c(m)]); bar = np.full((30, 1200, 3), 30, np.uint8); cv2.putText(bar, f'{p} #{i}: picture | rail mask | kept for the hole search ({n} pieces hidden)', (6, 21), 0, .6, (255, 255, 255), 1); T.append(np.vstack([bar, t]))
cv2.imwrite(sys.argv[1], np.vstack(T), [cv2.IMWRITE_JPEG_QUALITY, 80])
