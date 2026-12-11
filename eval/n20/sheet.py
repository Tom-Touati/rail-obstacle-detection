"""N20 look sheet: python sheet.py set.npz meta.pkl out.png [--n 12] : rows = kind x pasted, columns = patches sorted by person-equivalent height, at the network's scale (crop of 3.5 hp)"""
import argparse, pickle
import cv2
import numpy as np


def view(p, hp, rows=(), size=150):
    s = size / (3.5 * hp); M = np.float64([[s, 0, size / 2 - 48 * s], [0, s, size * .7 - 70 * s]]); v = cv2.warpAffine(p, M, (size, size), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    for x, y, h, w, f in rows:
        if f:
            c = {1: (0, 255, 0), 2: (200, 200, 200), 3: (0, 160, 255)}[int(f)]; q = M @ [x, y, 1]; cv2.drawMarker(v, (int(q[0]), int(q[1])), c, cv2.MARKER_TILTED_CROSS, 7, 1); t = M @ [x, y - h, 1]; cv2.line(v, (int(t[0]) - 4, int(t[1])), (int(t[0]) + 4, int(t[1])), c, 1)
    return v


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('set'); ap.add_argument('meta'); ap.add_argument('out'); ap.add_argument('--n', type=int, default=12); ap.add_argument('--per', type=int, default=2); a = ap.parse_args(); z = np.load(a.set); x, hp, rows = z['x'], z['hp'], z['rows']; m = pickle.load(open(a.meta, 'rb')); rng = np.random.RandomState(0); T = []
    for k in sorted({(q['src'], q['kind'], q['paste']) for q in m}):
        ix = np.array([i for i, q in enumerate(m) if (q['src'], q['kind'], q['paste']) == k]); ix = rng.choice(ix, min(len(ix), a.n * a.per), False); ix = ix[np.argsort(hp[ix])]
        for r in range(a.per):
            t = []
            for i in ix[r::a.per][:a.n]:
                v = view(x[i], hp[i], rows[i] if r else ()); cv2.putText(v, f'{hp[i]:.0f}px', (2, 146), 0, .4, (0, 255, 255), 1); t.append(v)
            t += [np.zeros((150, 150, 3), np.uint8)] * (a.n - len(t)); cv2.putText(t[0], f"{k[0]} {k[1]} {'paste' if k[2] else ''}", (2, 12), 0, .42, (0, 0, 255), 1); T.append(np.hstack(t))
    cv2.imwrite(a.out, np.vstack(T))
