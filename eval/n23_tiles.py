"""N23 pictures: zoomed frames with the horizon and the expected foot row at the persons' radar distance (red = INS of v25, blue = image + slope, report-only)."""
import os, sys
import cv2, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
PKG = sys.argv[1]
from n23_base import FR
from n23_score import B, N, OUT, odo
z = np.load(os.path.join(OUT, 'run_Sfull.npz')); o = np.argsort(z['Z']); ZZ, HH = z['Z'][o], z['H'][:, o]; F, f = 10994., 4655.
RED, BLU = (60, 60, 235), (235, 140, 30)
def hz(i, Z, m): return B[i, 2] if m == 0 else float(np.interp(Z, ZZ, HH[i]))
def tile(i, W=530, Hh=400, s=1141.96, name='right person'):
    im = cv2.imread(FR[i][2]); Z = s - odo[i]; hp = f * 1.7 / Z; k = min(9.0, max(1.5, Hh / (4.2 * hp + 2 * 14))); vc = hz(i, Z, 0) + F / Z - .6 * hp; uc = 655
    M = np.array([[k, 0, W / 2 - k * uc], [0, k, Hh * .5 - k * vc]]); t = cv2.warpAffine(im, M, (W, Hh), flags=cv2.INTER_CUBIC)
    y = lambda v: int(round(k * (v + .5 - vc) + Hh * .5))
    for m, c in ((0, RED), (1, BLU)):
        h = hz(i, Z, m); r = h + F / Z; x0, x1 = (4, 150) if m == 0 else (W - 150, W - 4)
        cv2.line(t, (x0, y(r)), (x1, y(r)), c, 3); cv2.line(t, (int(W * .28) if m == 0 else int(W * .52), y(r)), (int(W * .48) if m == 0 else int(W * .72), y(r)), c, 1)
        for x in range(x0, x1, 16): cv2.line(t, (x, y(h)), (x + 8, y(h)), c, 2)
    cv2.rectangle(t, (0, 0), (W, 30), (20, 20, 20), -1); cv2.putText(t, f'frame {i}, {name} {Z:.0f} m', (8, 22), 0, .68, (255, 255, 255), 2, cv2.LINE_AA)
    return t
if __name__ == '__main__':
    idx = [int(x) for x in sys.argv[2].split(',')]; T = [tile(i) for i in idx]; n = int(sys.argv[4])
    cv2.imwrite(sys.argv[3], np.vstack([np.hstack(T[a:a + n]) for a in range(0, len(T), n)]))
