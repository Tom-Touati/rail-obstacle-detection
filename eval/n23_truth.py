"""N23 label-free ground truth (hindsight, offline only): the image row of fixed places on the track bed.

For frame t and distance Z the same stretch of track bed (0.82 Z .. 1.25 Z ahead, 1.9 m left to 3.3 m right of the centre) is taken from the LATER frame in which the
train stands 0.55 - 0.8 Z before it, resampled to frame t (ground plane, odometer travel) and matched by correlation over +-14 rows
and +-16 columns. Column means are removed, so the rails themselves (the same at every distance) do not count. The answer is
g(t, Z): the horizon row for which row = g + F_FOOT / Z is right at that place. A row error e in the later frame shrinks by the
square of the distance ratio, so the chain 40 -> 60 -> 100 -> 170 -> 290 m does not build up errors. Uses neither INS pitch nor the new horizon.
    python eval/n23_truth.py <package folder>"""
import os, sys
from multiprocessing import Pool
import cv2
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from n23_base import FR, OUT, P, gray
Zs = [50., 60., 80., 100., 130., 170., 220., 290., 400.]
REF = {50.: 40., 60.: 40., 80.: 50., 100.: 60., 130.: 80., 170.: 100., 220.: 130., 290.: 170., 400.: 220.}
F, f = P.F_FOOT, P.F_PX
NR, NC = 40, 60
X0, X1 = -1.9, 3.3                                                   # m; left of this the fence aliases
DV, DU = np.arange(-14, 14.01, .5), np.arange(-16, 16.01, 2.)
ROLL = np.deg2rad(P.ROLL_DEG)


def grid(Z):
    lo, hi = F / (1.25 * Z), F / (max(.82, 1 - .2 * Z / 50) * Z) if Z > 60 else F / (.85 * Z)                        # rows under the horizon in the target frame
    a = lo + (np.arange(NR) + .5) / NR * (hi - lo)
    return F / a, X0 + (np.arange(NC) + .5) / NC * (X1 - X0), (hi - lo) / NR


def sample(g, gh, u0, zz, xx):
    v = gh + F / zz; u = u0 + f * xx / zz
    du, dv = u - P.U_VP, v - P.V_H                                # camera roll: right side down
    return cv2.remap(g, (u - ROLL * dv).astype(np.float32), (v + ROLL * du).astype(np.float32), cv2.INTER_LINEAR)


def norm(p):
    p = cv2.GaussianBlur(p.astype(np.float32), (0, 0), .8); p = p - p.mean(0, keepdims=True)
    p = p / (np.sqrt(cv2.blur(p * p, (15, 15))) + 2.0)             # local contrast, so one strong edge does not decide alone
    return p / (np.linalg.norm(p) + 1e-6)


def patch_ref(g, gh, u0, zt, xx, d, dz_rows):
    """later frame, averaged over the footprint of one target pixel"""
    n, m = 5, 3; acc = 0
    a = F / zt
    for k in range(n):
        for j in range(m):
            zz = F / (a + ((k + .5) / n - .5) * max(1.0, dz_rows)) - d
            x = xx + ((j + .5) / m - .5) * 1.0 * zt[:, None] / f
            acc = acc + sample(g, gh, u0, np.repeat(zz[:, None], NC, 1), x)
    return acc / (n * m)


def match(gt, gr, ghr, u0r, Z, d, g0, u0t):
    zt, xt, dr = grid(Z); zg = np.repeat(zt[:, None], NC, 1).astype(np.float32); xg = np.repeat(xt[None], NR, 0)
    T = norm(patch_ref(gr, ghr, u0r, zt, xg, d, dr))
    S = np.zeros((len(DV), len(DU)))
    for i, dv in enumerate(DV):
        for j, du in enumerate(DU):
            S[i, j] = (norm(sample(gt, g0 + dv, u0t + du, zg, xg)) * T).sum()
    i, j = np.unravel_index(S.argmax(), S.shape); s = S[i, j]
    far = S.copy(); far[max(0, i - 5):i + 6] = -1; second = far.max()
    o = 0.
    if 0 < i < len(DV) - 1:
        a, b, c = S[i - 1, j], s, S[i + 1, j]; o = .5 * (a - c) / (a - 2 * b + c - 1e-9)
    edge = i in (0, len(DV) - 1)
    return g0 + DV[i] + .5 * o, u0t + DU[j], s, second, edge


def run(a):
    cv2.setNumThreads(1)
    Z, idx, odo, G, U, g0 = a; cache = {}; out = []
    r = REF[Z]
    for t in idx:
        tgt = odo[t] + Z - r; n = int(np.searchsorted(odo, tgt))
        if n >= len(odo) or odo[n] - odo[n - 1] > 3 or n <= t or not np.isfinite(G[n]):
            out.append([np.nan] * 5); continue
        for k in (t, n):
            if k not in cache:
                cache[k] = gray(k).astype(np.float32)
        out.append(match(cache[t], cache[n], G[n], U[n], Z, odo[n] - odo[t], g0[t], P.U_VP))
        cache = {k: v for k, v in cache.items() if k in (t, n) or k > t}
    return np.array(out, float)


if __name__ == '__main__':
    z = np.load(os.path.join(OUT, 'base.npz')); odo = z['base'][:, 1].copy(); N = len(odo); odo = np.maximum.accumulate(odo)
    g0 = np.full(N, 355.)                                         # search centre: fixed row, so no method is favoured
    G = {40.: g0.copy()}; U = {40.: np.full(N, P.U_VP)}; R = []
    with Pool(4) as p:
        for Z in Zs:
            ch = np.array_split(np.arange(N), 12)
            r = np.concatenate(p.map(run, [(Z, c, odo, G[REF[Z]], U[REF[Z]], g0) for c in ch])); R.append(r)
            ok = (r[:, 2] > .4) & (r[:, 2] - r[:, 3] > .08) & (r[:, 4] == 0)
            # as a reference for farther places: accepted values, running median fills short gaps
            x = np.where(ok, r[:, 0], np.nan); y = np.where(ok, r[:, 1], np.nan); i = np.arange(N); q = np.isfinite(x)
            G[Z], U[Z] = np.interp(i, i[q], x[q], right=np.nan), np.interp(i, i[q], y[q], right=np.nan)
            print(Z, 'ok', ok.sum(), 'ncc', np.nanmedian(r[:, 2]).round(2), 'g med', np.nanmedian(x).round(1), 'sd', np.nanstd(x).round(2), flush=True)
    np.savez(os.path.join(OUT, 'truth.npz'), Z=Zs, R=np.array(R))
