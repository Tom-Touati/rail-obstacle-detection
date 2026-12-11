"""N30 pictures.   python eval/n30_grid.py <package> <out.png> "frame:caption|..." [sheet]"""
import os, sys
import cv2, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from n23_base import FR
from n23_score import B, N, OUT, R, ZS, odo
z = np.load(os.path.join(OUT, 'run_n30.npz')); H, ZQ = z['H'], z['Z']; RO = np.load(os.path.join(OUT, 'n30rows.npy'), allow_pickle=True); bd = dict(np.load(os.path.join(OUT, 'band.npz'))); p = np.load(os.path.join(OUT, 'people.npy')); F, f = 10994., 4655.
RED, BLU = (60, 60, 235), (235, 140, 30); COL = {0: (70, 200, 60), 1: (200, 60, 220), 2: (0, 165, 255), 3: (0, 165, 255), 4: (160, 160, 160), 5: None}
hz = lambda i, Z, m: B[i, 2] if m == 0 else float(np.interp(Z, ZQ, H[i]))
def tile(i, W=796, Hh=440, s=1141.96):
    im = cv2.imread(FR[i][2]); Z = s - odo[i]; hp = f * 1.7 / Z; k = min(9., max(1.5, Hh / (4.6 * hp + 30))); vc = B[i, 2] + F / Z - .1 * hp; uc = 655
    t = cv2.warpAffine(im, np.array([[k, 0, W / 2 - k * uc], [0, k, Hh / 2 - k * vc]]), (W, Hh), flags=cv2.INTER_CUBIC); y = lambda v: int(round(k * (v + .5 - vc) + Hh / 2)); x = lambda u: int(round(k * (u - uc) + W / 2))
    for v, why in zip(RO[i][1], RO[i][3]):
        c, w = bd['C'][i, v], bd['W'][i, v]
        if COL[why] is not None:
            for q in (c - w / 2, c + w / 2): cv2.rectangle(t, (x(q) - 3, y(v - .5)), (x(q) + 3, max(y(v + .5) - 1, y(v - .5))), COL[why], -1)
    for m, c in ((0, RED), (1, BLU)):
        r = hz(i, Z, m) + F / Z; x0, x1 = (4, 170) if m == 0 else (W - 170, W - 4); cv2.line(t, (x0, y(r)), (x1, y(r)), c, 4); cv2.line(t, ((x1, y(r)) if m == 0 else (x0, y(r))), (int(W * (.44 if m == 0 else .56)), y(r)), c, 1)
    cv2.rectangle(t, (0, 0), (W, 30), (20, 20, 20), -1); cv2.putText(t, f'frame {i}, right person {Z:.0f} m', (8, 22), 0, .68, (255, 255, 255), 2, cv2.LINE_AA); return t
def cap(i, txt):
    b = np.full((74, 796, 3), 250, np.uint8); cv2.putText(b, txt, (10, 28), 0, .72, (30, 30, 30), 2, cv2.LINE_AA); v = p[(p[:, 0] == i) & (p[:, 1] == 0)]; Z = 1141.96 - odo[i]
    if len(v):
        e = [v[0, 2] - hz(i, Z, m) - F / Z for m in (0, 1)]; cv2.putText(b, f'INS {e[0]:+.0f} rows', (10, 60), 0, .75, RED, 2, cv2.LINE_AA); cv2.putText(b, f'N30 {e[1]:+.0f} rows', (230, 60), 0, .75, (210, 120, 20), 2, cv2.LINE_AA); cv2.putText(b, '(+ = foot below the line)', (450, 60), 0, .65, (90, 90, 90), 1, cv2.LINE_AA)
    return np.vstack([tile(i), b])
if __name__ == '__main__':
    if len(sys.argv) > 4:
        T = [cv2.resize(tile(int(i)), (530, 293), interpolation=cv2.INTER_AREA) for i in sys.argv[3].split(',')]; cv2.imwrite(sys.argv[2], np.vstack([np.hstack(T[a:a + 4]) for a in range(0, len(T), 4)])); sys.exit()
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    plt.rcParams.update({'font.size': 17}); t = np.arange(N) / 5.; fig, a = plt.subplots(2, 1, figsize=(16, 10.6), dpi=100)
    for x, Z in ((a[0], 220.), (a[1], 100.)):
        k = list(ZS).index(Z); ok = (R[k, :, 2] > .4) & (R[k, :, 2] - R[k, :, 3] > .08) & (R[k, :, 4] == 0); g = np.where(ok, R[k, :, 0], np.nan)
        x.plot(t, g, '.', color='#222', ms=5, label='measured on the track bed afterwards'); x.plot(t, B[:, 2], color='#e03c3c', lw=2.4, label='INS horizon (v25)'); x.plot(t, H[:, list(ZQ).index(Z)], color='#1e78dc', lw=2, label='N30: images + band slope')
        x.set_xlim(0, 148); x.set_ylim(375, 332); x.grid(alpha=.3); x.set_ylabel('horizon row'); x.axvline(90, color='#888', ls='--'); x.set_title(f'Horizon for track {Z:.0f} m ahead (higher in the plot = higher in the picture)', loc='left', fontsize=18)
        for s in ('top', 'right'): x.spines[s].set_visible(False)
    a[0].legend(loc='upper left', frameon=False, ncol=3, fontsize=16); a[0].text(90.5, 374, 'already seen in N23: indicative', color='#555'); a[1].set_xlabel('seconds'); plt.tight_layout(); fig.canvas.draw(); top = np.asarray(fig.canvas.buffer_rgba())[:, :, 2::-1].copy()
    key = np.full((76, 1600, 3), 250, np.uint8); cv2.putText(key, "Long lines: where the right person's feet should be at the radar distance. Red = INS, blue = N30.", (10, 30), 0, .78, (30, 30, 30), 2, cv2.LINE_AA)
    cv2.putText(key, 'Band edges: green = row used, purple = covered by a body, orange = widened, grey = too far off.', (10, 64), 0, .78, (30, 30, 30), 2, cv2.LINE_AA)
    C = [cap(int(q.split(':', 1)[0]), q.split(':', 1)[1]) for q in sys.argv[3].split('|')]; gap = np.full((C[0].shape[0], 8, 3), 250, np.uint8)
    cv2.imwrite(sys.argv[2], np.vstack([top[:, :1600], key] + [np.hstack([C[a], gap, C[a + 1]]) for a in range(0, len(C), 2)]), [cv2.IMWRITE_PNG_COMPRESSION, 9]); print(os.path.getsize(sys.argv[2]) / 1e6, 'MB')
