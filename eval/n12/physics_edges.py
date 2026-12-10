"""Edge spread of the ride camera: near-vertical (or near-horizontal) straight step edges, slanted-edge method. Report 10-90 % rise, LSF sigma (robust: from the 16-84 % width), MTF at Nyquist, overshoot."""
import glob, sys, os
import cv2, numpy as np
R = sys.argv[1]; F = sorted(glob.glob(R + '/frames/*.jpg')); out = []
N = 28; H = 9                                            # rows per edge, half width
def esf(strip, pos):                                     # strip N x W, pos per row
    d = np.arange(strip.shape[1])[None] - pos[:, None]; b = np.arange(-7, 7.01, .25); q = np.digitize(d.ravel(), b); v = strip.ravel(); e = np.array([v[q == k].mean() if (q == k).any() else np.nan for k in range(1, len(b))]); return b[:-1] + .125, e
for fi in range(5, int(sys.argv[3]) if len(sys.argv) > 3 else len(F), 12):
    g0 = cv2.imread(F[fi], 0).astype(np.float32)
    for orient in ('v', 'h'):
        g = g0 if orient == 'v' else g0.T.copy()
        gx = np.zeros_like(g); gx[:, 1:-1] = g[:, 2:] - g[:, :-2]; a = np.abs(gx); pk = (a[:, 1:-1] >= a[:, :-2]) & (a[:, 1:-1] > a[:, 2:]) & (a[:, 1:-1] > 45); pk = np.pad(pk, ((0, 0), (1, 1))); per = {}
        for sg in (1, -1):
            m = cv2.dilate(((sg * gx) > 40).astype(np.uint8), np.ones((1, 11), np.uint8)); per[sg] = cv2.erode(m, np.ones((N, 1), np.uint8), anchor=(0, 0))
        for y in range(0, g.shape[0] - N, N // 2):
            for x in np.where(pk[y])[0]:
                if x < H + 3 or x > g.shape[1] - H - 3: continue
                s = np.sign(gx[y, x])
                if not per[int(s)][y, x]: continue
                xs = []; c = x
                for r in range(N):
                    w = a[y + r, c - 1:c + 2] * (np.sign(gx[y + r, c - 1:c + 2]) == s)
                    if w.max() < 35: break
                    c = c - 1 + int(w.argmax())
                    if c < H + 2 or c > g.shape[1] - H - 3: break
                    w5 = np.maximum(s * gx[y + r, c - 2:c + 3], 0); xs.append((w5 * np.arange(c - 2, c + 3)).sum() / w5.sum())
                if len(xs) < N: continue
                xs = np.array(xs); t = np.arange(N); k = np.polyfit(t, xs, 1); res = xs - np.polyval(k, t)
                if res.std() > .15 or abs(k[0]) * N < 1.0 or abs(k[0]) > .25: continue
                x0 = int(round(xs.mean())); S = np.stack([g[y + r, x0 - 12:x0 + 13] for r in range(N)]) if 12 < x0 < g.shape[1] - 13 else None
                if S is None: continue
                d, e = esf(S, np.polyval(k, t) - (x0 - 12))
                if np.isnan(e).any(): continue
                lo, hi = e[(d > -6) & (d < -3.5)], e[(d > 3.5) & (d < 6)]
                if lo.std() > 5 or hi.std() > 5: continue
                A, B = lo.mean(), hi.mean(); n = (e - A) / (B - A); m = (d > -3.5) & (d < 3.5)
                if abs(B - A) < 50: continue
                f = lambda q: np.interp(q, np.maximum.accumulate(n[m]), d[m])
                l = np.gradient(n, d); l = np.where(np.abs(d) < 4, l, 0); fr = np.array([.25, .375, .5]); mt = [abs((l * np.exp(-2j * np.pi * q * d)).sum() / l.sum()) for q in fr]
                out.append((fi, orient, x, y, B - A, f(.9) - f(.1), (f(.84) - f(.16)) / 2, *mt, n[m].max() - 1, -n[m].min()))
o = np.array([(r[0], r[1] == 'v', *r[2:]) for r in out], float); np.save(sys.argv[2], o)
for v, nm in ((1, 'vertical edges'), (0, 'horizontal edges')):
    q = o[o[:, 1] == v]; print(nm, 'n', len(q), 'frames', len(set(q[:, 0])))
    if len(q) < 5: continue
    for c, t in ((5, '10-90 % rise px'), (6, 'sigma px'), (7, 'MTF .25'), (8, 'MTF .375'), (9, 'MTF .5 (Nyquist)'), (10, 'overshoot'), (11, 'undershoot')):
        print(f'  {t:20s} p10 {np.percentile(q[:, c], 10):.2f} p25 {np.percentile(q[:, c], 25):.2f} median {np.median(q[:, c]):.2f} p75 {np.percentile(q[:, c], 75):.2f}')
