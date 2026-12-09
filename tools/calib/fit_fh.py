#!/usr/bin/env python3
"""Step 3 of the camera calibration: f*h from ground-feature motion and INS travel.

    python tools/calib/fit_fh.py   # needs out/matches.npz (match_ground.py) and out/rail_lines.csv (rail_lines.py)

Model. A point on the track bed at depth Z and lateral offset X images at
    v - v_h = F / Z,   u - u_vp = f X / Z = (X / h) (v - v_h),    with F = f * h.
When the train advances d metres (straight track), Z -> Z - d, so with a = v1 - v_h:
    v2 = v_h + delta_p + a / (1 - a d / F),     u2 = u_vp + eps_p + (u1 - u_vp) (v2 - v_h - delta_p) / a
delta_p and eps_p are a small per-pair image shift (the cab pitches/yaws a little between frames).
(u_vp, v_h) is the median rail vanishing point (rail_lines.csv).

Only matches on the track bed are used: |X/h| = |u1 - u_vp| / a < XMAX (own and neighbouring bed) and
a > AMIN (Z < F / AMIN). Static points above the bed (fence posts, the wall, rail heads) move less than the
ground model predicts and are rejected by the robust loss. For each candidate F the per-pair shifts are
solved by a robust (Huber-like, iterated) mean, and F is chosen by minimising the total truncated squared
residual. Uncertainty: bootstrap over pairs (resampling whole time blocks of 20 s, so that correlated errors
within one stretch of the ride count once), plus a per-segment breakdown.
"""
import csv
import json
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'out')
XMAX = 1.2
AMIN = 25.0
CLIP = 2.0   # px, truncation of the squared residual
NMAX = 300000  # random subsample of bed matches (speed)


def load():
    z = np.load(os.path.join(OUT, 'matches.npz'))
    m, pairs = z['matches'], z['pairs']
    rl = list(csv.DictReader(open(os.path.join(OUT, 'rail_lines.csv'))))
    u_vp = np.median([float(r['u_vp']) for r in rl])
    v_h = np.median([float(r['v_vp']) for r in rl])
    return m, pairs, u_vp, v_h


def residuals(F, pid, x1, y1, x2, y2, d, u_vp, v_h, npair, iters=3):
    a = y1 - v_h
    den = 1 - a * d / F
    ok = den > 0.2
    a2 = np.where(ok, a / np.where(ok, den, 1), 1e9)
    ry = y2 - (v_h + a2)
    rx = x2 - (u_vp + (x1 - u_vp) * a2 / a)
    dy = np.zeros(npair)
    dx = np.zeros(npair)
    for _ in range(iters):
        wy = np.clip(CLIP / np.maximum(np.abs(ry - dy[pid]), 1e-6), 0, 1) * ok
        wx = np.clip(CLIP / np.maximum(np.abs(rx - dx[pid]), 1e-6), 0, 1) * ok
        dy = np.bincount(pid, wy * ry, npair) / np.maximum(np.bincount(pid, wy, npair), 1e-9)
        dx = np.bincount(pid, wx * rx, npair) / np.maximum(np.bincount(pid, wx, npair), 1e-9)
    ey = ry - dy[pid]
    ex = rx - dx[pid]
    return ey, ex, ok


def cost(F, data, sel=None):
    pid, x1, y1, x2, y2, d, u_vp, v_h, npair = data
    ey, ex, ok = residuals(F, pid, x1, y1, x2, y2, d, u_vp, v_h, npair)
    c = np.minimum(ey ** 2, CLIP ** 2) + np.minimum(ex ** 2, CLIP ** 2)
    c = np.where(ok, c, 2 * CLIP ** 2)
    if sel is not None:
        c = c * sel
    return c


def best_F_from(cmat, grid, w=None):
    """F minimising the (weighted) summed cost, from a precomputed cost matrix (grid x matches)."""
    costs = cmat @ (np.ones(cmat.shape[1], np.float32) if w is None else w.astype(np.float32))
    k = int(np.argmin(costs))
    if 0 < k < len(grid) - 1:   # parabolic refinement
        c0, c1, c2 = costs[k - 1:k + 2]
        den = c0 - 2 * c1 + c2
        off = 0.5 * (c0 - c2) / den if den > 0 else 0
        return float(grid[k] + off * (grid[1] - grid[0]))
    return float(grid[k])


def main():
    m, pairs, u_vp, v_h = load()
    pid = m[:, 0].astype(int)
    x1, y1, x2, y2 = m[:, 1], m[:, 2], m[:, 3], m[:, 4]
    a = y1 - v_h
    xr = (x1 - u_vp) / np.maximum(a, 1e-3)
    sel = (a > AMIN) & (np.abs(xr) < XMAX)
    rng = np.random.default_rng(0)
    idx = np.flatnonzero(sel)
    if len(idx) > NMAX:
        idx = np.sort(rng.choice(idx, NMAX, replace=False))
    pid, x1, y1, x2, y2 = pid[idx], x1[idx], y1[idx], x2[idx], y2[idx]
    npair = len(pairs)
    d = pairs[pid, 8]
    data = (pid, x1, y1, x2, y2, d, u_vp, v_h, npair)
    print(f'vanishing point ({u_vp:.1f}, {v_h:.1f}); {sel.sum()} bed matches, using {len(idx)} '
          f'in {len(np.unique(pid))} pairs', flush=True)

    coarse = np.arange(8000, 13001, 100)
    cc = np.array([cost(G, data).sum() for G in coarse])
    F0 = coarse[int(np.argmin(cc))]
    grid = np.arange(F0 - 600, F0 + 601, 15.0)
    cmat = np.array([cost(G, data) for G in grid], np.float32)      # (grid, matches)
    F = best_F_from(cmat, grid)
    ey, ex, ok = residuals(F, pid, x1, y1, x2, y2, d, u_vp, v_h, npair)
    inl = ok & (np.abs(ey) < CLIP) & (np.abs(ex) < CLIP)
    print(f'F = f*h = {F:.0f}; inliers {inl.mean():.1%}, inlier rms y {np.sqrt(np.mean(ey[inl]**2)):.2f} px '
          f'x {np.sqrt(np.mean(ex[inl]**2)):.2f} px')

    t = pairs[pid, 4]
    k = pairs[pid, 3]
    per = {f'k={kk}': best_F_from(cmat, grid, k == kk) for kk in (1, 2, 3)}
    for kk, v in per.items():
        print(f'  frame gap {kk}: F = {v:.0f}')
    t0 = pairs[:, 4].min()
    seg = []
    for s0 in np.arange(t0, t.max() + 1, 20000):
        w = (t >= s0) & (t < s0 + 20000)
        if w.sum() < 300:
            continue
        seg.append(((s0 - t0) / 1000, (s0 + 20000 - t0) / 1000, int(w.sum()), best_F_from(cmat, grid, w)))
        print(f'  t {seg[-1][0]:5.0f}-{seg[-1][1]:5.0f} s after first pair: n={seg[-1][2]:6d}  F = {seg[-1][3]:.0f}')
    bands = []
    for lo, hi in ((25, 60), (60, 120), (120, 200), (200, 370)):
        w = (y1 - v_h >= lo) & (y1 - v_h < hi)
        if w.sum() > 300:
            bands.append((lo, hi, int(w.sum()), best_F_from(cmat, grid, w)))
            print(f'  rows {lo:3d}-{hi:3d} px below horizon (Z {F/hi:5.0f}-{F/lo:5.0f} m): n={int(w.sum())}  F = {bands[-1][3]:.0f}')
    lat = []
    xr = (x1 - u_vp) / (y1 - v_h)
    for lo, hi in ((-XMAX, -0.35), (-0.35, 0.35), (0.35, XMAX)):
        w = (xr >= lo) & (xr < hi)
        lat.append((lo, hi, int(w.sum()), best_F_from(cmat, grid, w)))
        print(f'  X/h in [{lo:+.2f},{hi:+.2f}): n={int(w.sum())}  F = {lat[-1][3]:.0f}')

    # block bootstrap over 20 s stretches of the ride
    blocks = np.floor((t - t0) / 20000).astype(int)
    nb = blocks.max() + 1
    bsum = np.stack([np.bincount(blocks, cmat[i], nb) for i in range(len(grid))])   # (grid, blocks)
    boots = []
    for _ in range(1000):
        cnt = np.bincount(rng.integers(0, nb, nb), minlength=nb)
        boots.append(grid[int(np.argmin(bsum @ cnt))])
    boots = np.array(boots)
    sd = float(np.std(boots))
    print(f'block bootstrap: F sd {sd:.0f} ({sd / F:.2%}); 2.5-97.5 % {np.percentile(boots, 2.5):.0f}-{np.percentile(boots, 97.5):.0f}')

    # per-pair shifts (cab pitch jitter between the frames of a pair)
    a = y1 - v_h
    a2 = a / (1 - a * d / F)
    ry = y2 - (v_h + a2)
    dy = np.array([np.median(ry[pid == p]) if np.any(pid == p) else np.nan for p in range(npair)])

    res = {'F': F, 'bootstrap_sd': sd, 'u_vp': float(u_vp), 'v_h': float(v_h),
           'n_bed_matches': int(sel.sum()), 'n_used': int(len(idx)), 'n_pairs': int(len(np.unique(pid))),
           'inlier_frac': float(inl.mean()), 'inlier_rms_y_px': float(np.sqrt(np.mean(ey[inl] ** 2))),
           'inlier_rms_x_px': float(np.sqrt(np.mean(ex[inl] ** 2))),
           'by_gap': per, 'by_segment': seg, 'by_row_band': bands, 'by_lateral': lat,
           'pair_vertical_shift_px': {'median': float(np.nanmedian(dy)), 'sd': float(np.nanstd(dy))}}
    json.dump(res, open(os.path.join(OUT, 'fh_fit.json'), 'w'), indent=1)
    np.save(os.path.join(OUT, 'pair_dy.npy'), dy)


if __name__ == '__main__':
    main()
