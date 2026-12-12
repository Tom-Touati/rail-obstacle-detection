"""Step 12 picture: the far crop by each enhancement, with what the segmenter's second look says on it.
    python sr12_picture.py STUDY_DIR OUT.jpg [COLUMN ...]     COLUMN = ride:near900, ext:person8-12_3, sim:sim10_4, ride:pole5 ... (files pic_<set>_<key>.npz of sr12_study.py)
One row per method, one column per crop. Shown: the 48 x 48 source pixels around the foot point (enlarged 4 x by the method, then 2 x for the page).
Red line = the segmenter's 'person' piece (person probability over 0.5), yellow = over 0.1; green box = the person-sized box with the best score when
it is above far25.json's threshold; the number = that score x 1000 (threshold 2.9)."""
import os, sys

import cv2
import numpy as np

from common import *
import sr12

ROWS = ['bilinear', 'bicubic', 'clahe', 'usm', 'resrgan', 'swinir', 'rbvsr5', 'bvsrpp5', 'mf_mean5', 'drizzle9', 'tden5', 'nlm5']
X0, Y0, W, K = 24, 34, 48, 2


def cell(crop, m, Z, s, y, x, T, hk):
    S = sr12.SC; c = crop[Y0 * S:(Y0 + W) * S, X0 * S:(X0 + W) * S].copy(); c = cv2.resize(c, None, fx=K, fy=K, interpolation=cv2.INTER_CUBIC)
    mm = cv2.resize(m.astype(np.float32), None, fx=S * K, fy=S * K, interpolation=cv2.INTER_LINEAR)[Y0 * S * K:(Y0 + W) * S * K, X0 * S * K:(X0 + W) * S * K]
    for lv, col in ((0.1, (0, 255, 255)), (0.5, (0, 0, 255))):
        cs, _ = cv2.findContours((mm > lv).astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE); cv2.drawContours(c, cs, -1, col, 1)
    if s > T:
        hp = hk / Z; w, h = 0.35 * hp, 0.9 * hp; f = S * K; cv2.rectangle(c, (int((x - w / 2 - X0) * f), int((y - h - Y0) * f)), (int((x + w / 2 - X0 + 1) * f), int((y - Y0 + 1) * f)), (0, 255, 0), 1)
    cv2.putText(c, f'{1e3 * s:.1f}', (4, 16), 0, 0.5, (0, 0, 0), 3); cv2.putText(c, f'{1e3 * s:.1f}', (4, 16), 0, 0.5, (0, 255, 0) if s > T else (255, 255, 255), 1)
    return c


if __name__ == '__main__':
    d, out, cols = sys.argv[1], sys.argv[2], sys.argv[3:]; T = load(os.path.join(REPO, 'solution_v26', 'far25.json'))['single']['threshold']; hk = 4655.0 * 1.7
    Z = [np.load(os.path.join(d, 'pic_%s_%s.npz' % tuple(c.split('=')[0].split(':')))) for c in cols]; rows = [r for r in ROWS if any(f'{r}__crop' in z for z in Z)]; n = W * sr12.SC * K; lab = 150
    page = np.full((40 + len(rows) * (n + 4), lab + len(cols) * (n + 4), 3), 255, np.uint8)
    for j, c in enumerate(cols):
        z = Z[j]; meta = z['bilinear__meta']; t = c.split('=')[1] if '=' in c else c.split(':')[1]; cv2.putText(page, f'{t} ({hk / meta[0]:.0f} px)', (lab + j * (n + 4) + 4, 26), 0, 0.55, (0, 0, 0), 1, cv2.LINE_AA)
        for i, r in enumerate(rows):
            if f'{r}__crop' not in z: continue
            me = z[f'{r}__meta']; page[40 + i * (n + 4):40 + i * (n + 4) + n, lab + j * (n + 4):lab + j * (n + 4) + n] = cell(z[f'{r}__crop'], z[f'{r}__map'], me[0], me[1], int(me[2]), int(me[3]), T, hk)
    for i, r in enumerate(rows): cv2.putText(page, 'raw (bilinear)' if r == 'bilinear' else r, (6, 40 + i * (n + 4) + n // 2), 0, 0.55, (0, 0, 0), 1, cv2.LINE_AA)
    cv2.imwrite(out, page, [cv2.IMWRITE_JPEG_QUALITY, 90]); print(out, page.shape)
