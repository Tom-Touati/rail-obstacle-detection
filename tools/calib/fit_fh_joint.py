#!/usr/bin/env python3
"""Step 3b: joint fit of F per lateral surface class with one shared vertical image shift per frame pair.

    python tools/calib/fit_fh_joint.py     # -> out/fh_joint.json, out/fh_profile.csv, out/fh_profile.png

Why: the track bed is not one plane. Ballast in the four-foot lies below the rail tops, cess/shoulders and the
concrete trough on the right are at other heights. A point on a surface at height h_s below the camera gives
v - v_h = f h_s / Z, so each surface has its own F_s = f h_s. A single-F fit mixes them, and a per-pair
vertical shift (cab pitch jitter between the two frames) fitted under the wrong F leaks into F. Here:

    v2 = v_h + dy_p + a / (1 - a d / F_c),   a = v1 - v_h

with F_c one value per class c (bins of r = (u1 - u_vp)/a, i.e. lateral position / surface height, plus the two
rail-head strips) and dy_p one value per pair, shared by all classes. Alternate: dy_p = robust mean of the
residuals given F_c; F_c = argmin over a grid of the truncated squared residual given dy_p. Uncertainty of each
F_c: block bootstrap over 20 s stretches of the ride, holding dy_p fixed.
"""
import csv
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'out')
sys.path.insert(0, HERE)
from fit_fh import load, AMIN, CLIP  # noqa: E402

W_EDGES = 1.435 + 0.072
RMAX, BIN = 1.4, 0.04
GRID = np.arange(9600, 12601, 20.0)
NMAX = 300000   # random subsample of the non-rail matches (memory); all rail-strip matches are kept


def rotate(x, y, u_vp, v_h, roll_deg):
    """Undo a camera roll: rotate image points about the vanishing point so the rail plane's horizon is level.
    roll_deg + = camera rolled clockwise as seen from behind (its right side down); the image content then
    appears rotated counter-clockwise, and the rail plane's horizon rises to the right."""
    c, s = np.cos(np.radians(roll_deg)), np.sin(np.radians(roll_deg))
    dx, dy = x - u_vp, y - v_h
    return u_vp + c * dx - s * dy, v_h + s * dx + c * dy


def main(roll_deg=0.0, save=True):
    m, pairs, u_vp, v_h = load()
    m = m.copy()
    m[:, 1], m[:, 2] = rotate(m[:, 1], m[:, 2], u_vp, v_h, roll_deg)
    m[:, 3], m[:, 4] = rotate(m[:, 3], m[:, 4], u_vp, v_h, roll_deg)
    rl = list(csv.DictReader(open(os.path.join(OUT, 'rail_lines.csv'))))
    q = np.array([min(float(r['qL']), float(r['qR'])) for r in rl])
    sL = float(np.median([float(r['sL']) for r, qq in zip(rl, q) if qq > 150]))
    sR = float(np.median([float(r['sR']) for r, qq in zip(rl, q) if qq > 150]))
    # rail lines in the de-rolled image: a line u - u_vp = s (v - v_h) becomes slope (s c - sn)/(s sn + c)
    c_, s_ = np.cos(np.radians(roll_deg)), np.sin(np.radians(roll_deg))
    sL, sR = (sL * c_ - s_) / (sL * s_ + c_), (sR * c_ - s_) / (sR * s_ + c_)
    head = 0.072 / W_EDGES * (sR - sL)

    pid = m[:, 0].astype(int)
    x1, y1, y2 = m[:, 1], m[:, 2], m[:, 4]
    a = y1 - v_h
    r = (x1 - u_vp) / np.maximum(a, 1e-3)
    sel = (a > AMIN) & (np.abs(r) < RMAX)
    on_rail = ((r >= sL) & (r < sL + head)) | ((r >= sR) & (r < sR + head))
    rest = np.flatnonzero(sel & ~on_rail)
    rng0 = np.random.default_rng(0)
    if len(rest) > NMAX:
        drop = np.setdiff1d(rest, rng0.choice(rest, NMAX, replace=False))
        sel[drop] = False
    pid, y1, y2, r, a = pid[sel], y1[sel].astype(float), y2[sel].astype(float), r[sel], a[sel]
    d = pairs[pid, 8]
    npair = len(pairs)

    # classes: lateral bins, and the two rail-head strips as their own classes
    nbin = int(round(2 * RMAX / BIN))
    cls = np.clip(((r + RMAX) / BIN).astype(int), 0, nbin - 1)
    railL = (r >= sL) & (r < sL + head)
    railR = (r >= sR) & (r < sR + head)
    cls[railL], cls[railR] = nbin, nbin + 1
    ncls = nbin + 2
    names = [f'r{-RMAX + (i + 0.5) * BIN:+.2f}' for i in range(nbin)] + ['rail_left', 'rail_right']

    t = pairs[pid, 4]
    blocks = np.floor((t - t.min()) / 20000).astype(int)
    nb = blocks.max() + 1

    # motion term for every grid value (grid x matches), reused in every iteration
    den = 1 - a[None, :] * d[None, :] / GRID[:, None]
    mot = np.where(den > 0.2, a[None, :] / np.maximum(den, 0.2), np.nan).astype(np.float32)

    Fc = np.full(ncls, 10800.0)
    dy = np.zeros(npair)
    for it in range(8):
        gi = np.clip(np.searchsorted(GRID, Fc[cls]), 0, len(GRID) - 1)
        pred = v_h + mot[gi, np.arange(len(a))]
        res = y2 - pred
        okr = np.isfinite(res)
        res0 = np.where(okr, res, 0)
        for _ in range(4):
            w = np.clip(CLIP / np.maximum(np.abs(res0 - dy[pid]), 1e-6), 0, 1) * okr
            dy = np.bincount(pid, w * res0, npair) / np.maximum(np.bincount(pid, w, npair), 1e-9)
        e = y2[None, :] - v_h - dy[pid][None, :] - mot                      # grid x matches
        c = np.where(np.isfinite(e), np.minimum(e ** 2, CLIP ** 2), CLIP ** 2).astype(np.float32)
        key = cls * nb + blocks
        cb = np.stack([np.bincount(key, c[g], ncls * nb) for g in range(len(GRID))]).reshape(len(GRID), ncls, nb)
        tot = cb.sum(2)
        new = GRID[np.argmin(tot, 0)]
        change = np.max(np.abs(new - Fc))
        Fc = new.astype(float)
        print(f'iter {it}: rails {Fc[nbin]:.0f} / {Fc[nbin + 1]:.0f}, max change {change:.0f}', flush=True)
        if change < 1:
            break

    def refine(totc):
        k = int(np.argmin(totc))
        if 0 < k < len(GRID) - 1:
            c0, c1, c2 = totc[k - 1:k + 2]
            dd = c0 - 2 * c1 + c2
            return float(GRID[k] + (0.5 * (c0 - c2) / dd if dd > 0 else 0) * (GRID[1] - GRID[0]))
        return float(GRID[k])

    rng = np.random.default_rng(0)
    n_c = np.bincount(cls, minlength=ncls)
    Fbest = np.array([refine(tot[:, i]) for i in range(ncls)])
    boots = []
    for _ in range(500):
        cnt = np.bincount(rng.integers(0, nb, nb), minlength=nb).astype(np.float32)
        boots.append(GRID[np.argmin(cb @ cnt, 0)])
    boots = np.array(boots)
    sd = boots.std(0)
    # both rails together
    both = refine(tot[:, nbin] + tot[:, nbin + 1])
    both_boot = np.array([GRID[np.argmin((cb[:, nbin] + cb[:, nbin + 1]) @ np.bincount(rng.integers(0, nb, nb), minlength=nb).astype(np.float32))]
                          for _ in range(500)])
    print(f'rail-top plane: left {Fbest[nbin]:.0f} +- {sd[nbin]:.0f}, right {Fbest[nbin + 1]:.0f} +- {sd[nbin + 1]:.0f}, '
          f'both {both:.0f} +- {both_boot.std():.0f}  (n = {n_c[nbin]}, {n_c[nbin + 1]})')
    print('pair shift dy: sd %.2f px, median %.2f px' % (np.std(dy), np.median(dy)))

    centers = -RMAX + (np.arange(nbin) + 0.5) * BIN
    with open(os.path.join(OUT, 'fh_profile.csv'), 'w', newline='') as f:
        wr = csv.writer(f)
        wr.writerow(['class', 'r_center', 'n', 'F', 'F_boot_sd'])
        for i in range(ncls):
            rc = centers[i] if i < nbin else (sL + head / 2 if i == nbin else sR + head / 2)
            wr.writerow([names[i], f'{rc:.3f}', int(n_c[i]), f'{Fbest[i]:.1f}', f'{sd[i]:.1f}'])
    # four-foot ballast: bins fully between the rail strips with a head-width margin
    ff = [i for i in range(nbin) if centers[i] - BIN / 2 >= sL + 2 * head and centers[i] + BIN / 2 <= sR - head]
    ff_tot = tot[:, ff].sum(1)
    F_ff = refine(ff_tot)
    ff_boot = np.array([GRID[np.argmin(cb[:, ff].sum(1) @ np.bincount(rng.integers(0, nb, nb), minlength=nb).astype(np.float32))]
                        for _ in range(500)])
    print(f'four-foot ballast (bins {centers[ff[0]]:+.2f}..{centers[ff[-1]]:+.2f}): {F_ff:.0f} +- {ff_boot.std():.0f}')

    out = {'u_vp': u_vp, 'v_h': v_h, 'sL': sL, 'sR': sR, 'head_r': head,
           'rail_left': {'F': Fbest[nbin], 'sd': float(sd[nbin]), 'n': int(n_c[nbin])},
           'rail_right': {'F': Fbest[nbin + 1], 'sd': float(sd[nbin + 1]), 'n': int(n_c[nbin + 1])},
           'rail_both': {'F': both, 'sd': float(both_boot.std())},
           'four_foot': {'F': F_ff, 'sd': float(ff_boot.std()), 'r_range': [float(centers[ff[0]] - BIN / 2), float(centers[ff[-1]] + BIN / 2)]},
           'pair_dy_px': {'sd': float(np.std(dy)), 'median': float(np.median(dy))},
           'n_matches': int(len(a)), 'n_pairs': int(len(np.unique(pid)))}
    out['roll_deg'] = roll_deg
    if not save:
        return out
    json.dump(out, open(os.path.join(OUT, 'fh_joint.json'), 'w'), indent=1)
    np.save(os.path.join(OUT, 'pair_dy_joint.npy'), dy)

    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(9, 3.8))
    ok = n_c[:nbin] > 300
    ax.errorbar(centers[ok], Fbest[:nbin][ok], yerr=sd[:nbin][ok], fmt='.-', lw=1, capsize=2, label='lateral bins')
    for i, s in ((nbin, sL), (nbin + 1, sR)):
        ax.axvspan(s, s + head, color='orange', alpha=0.35)
        ax.errorbar([s + head / 2], [Fbest[i]], yerr=[sd[i]], fmt='o', color='C3', capsize=3)
    ax.axhline(both, color='C3', lw=0.8, ls='--', label=f'rail-top plane F = {both:.0f}')
    ax.set_xlabel('r = (u - u_vp) / (v - v_h)   (= X / h for a point on the rail plane)')
    ax.set_ylabel('F = f * surface depth below camera  (px m)')
    ax.set_title('Ground-motion F across the track (orange: rail heads from rail_lines.py); larger F = lower surface')
    ax.grid(alpha=0.3)
    ax.legend(loc='lower left', fontsize=8)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, 'fh_profile.png'), dpi=110)
    return out


if __name__ == '__main__':
    main(float(sys.argv[1]) if len(sys.argv) > 1 else 0.0)
