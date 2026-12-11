"""N14: distance of an object only the camera sees, from all its foot rows so far (switch: N14_DIST=1, default 0 = v25 exactly).
v25 takes the median of the last 15 foot-row distances. Here ONE position on the line is fitted to every foot row of the track: the
foot of a still object at S must be at row horizon + F / (S - odometer). The fit is done in image rows, so near views count more than far ones.
  * TAU 0.6: rows above the prediction count 0.4, below 0.6, because soles and legs that the mask misses only ever lift the foot.
  * Frames with painted-over legs are left out: the marked area is shorter than DROP of the person's own learnt height (no 1.7 m assumed)
    while the head is where this person's head should be.
Returns (position, sd): sd from the horizon jitter (neighbouring frames are alike, RHO) plus 2 % for lens, ballast height and soles."""
import os
import numpy as np
import params as P

ON = os.environ.get('N14_DIST', '0') == '1'
KEEP, TAU, DROP, Q, HEAD, RHO, SYS = 150, 0.6, 0.85, 80, 0.15, 0.75, 0.02


def fit(a):
    dv, o = np.maximum(.5, a[:, 0] - a[:, 3]), a[:, 4] - a[-1, 4]
    c = float(np.median(P.F_FOOT / dv + o)); lo, hi = .55 * c, 1.45 * c
    for _ in range(3):                                    # coarse to fine search, Huber loss
        g = np.linspace(max(lo, 3.), hi, 61); r = (dv[None] - P.F_FOOT / np.maximum(g[:, None] - o[None], 1.)) / P.HORIZON_SD_PX
        L = np.where(abs(r) < 1, .5 * r * r, abs(r) - .5) * np.where(r < 0, 1 - TAU, TAU) * 2
        k = int(np.argmin(L.sum(1))); st = g[1] - g[0]; lo, hi = g[k] - 2 * st, g[k] + 2 * st
    return float(g[k])


def estimate(hist):
    """hist: [(foot row, head row, height px, horizon row, odometer)], oldest first -> (position on the line m, sd m)"""
    a = np.array(hist[-KEEP:], float); Z0 = fit(a); Z = np.maximum(Z0 - a[:, 4] + a[-1, 4], 3.); size = a[:, 2] * Z / P.F_PX; size_p = np.percentile(size, Q)
    hp = size_p * P.F_PX / Z; head = a[:, 3] + P.F_FOOT / Z - hp
    bad = (size < DROP * size_p) & (abs(a[:, 1] - head) < np.maximum(HEAD * hp, 1.5 * P.HORIZON_SD_PX))
    if bad.any() and (~bad).sum() >= 5:
        last = a[-1, 4]; a = a[~bad]; Z0 = fit(a) + a[-1, 4] - last
        Z = np.maximum(Z0 - a[:, 4] + last, 3.)
        return Z0 + last, sd(Z, Z0)
    return Z0 + a[-1, 4], sd(Z, Z0)


def sd(Z, now):
    info = float(np.sum((P.F_FOOT / Z ** 2 / P.HORIZON_SD_PX) ** 2))
    return float(np.hypot(np.sqrt((1 + RHO) / (1 - RHO) / info), SYS * max(now, 1.)))
