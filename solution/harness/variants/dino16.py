"""The straightened track strip that the DINOv3 strip detector (dino18.py) reads, its constants, and the evidence term of a strip track.
  strip     our track straight up the middle, +-2.5 m, RES px per metre, locally isotropic (a thing keeps its shape); strip row i shows picture
            row v = v_h + (v0 - v_h) exp(-i / (cam RES)). The axis is the centre line of the PREVIOUS picture's rail mask.
  patch     DINOv3 ViT-S/16 (patch 16, RES 48): a patch is 1/3 m, the strip 15 patches wide.
Constants were set on external DEV recordings (RESULTS.md steps 16 and 18); nothing here knows a class, a size or a colour."""
import math

import cv2
import numpy as np

MODEL = 'v3'                                                           # facebook/dinov3-vits16-pretrain-lvd1689m (Meta's DINOv3 licence), local folder D16_V3
P, RES, S_MIN, HALF_M = 16, 48.0, 6.0, 2.5
NC = int(2 * HALF_M * RES) // P; PM = P / RES
BUF_N, BUF_M, BUF_MIN, SIG0 = 100, 0.5, 8, 0.02                        # running level: last 100 strips, one per 0.5 m travelled; spread floor
ZT, MIN_PATCH, CLEAR_M = 3.0, 2, 1.7                                   # hot at Z >= 3; regions of >= 2 patches within 1.7 m of our axis
TOL_M, TOL_R, LAT_M = 3.0, 0.15, 1.0                                   # a region joins a track within max(3 m, 15 %) along, 1 m across
HITS, WIN, STAND, MISS = 6, 8, 10, 2                                   # confirmed: 6 of the last 8 pictures (or 10 in a row standing); coasts 2
AVG = 5                                                                # Z is averaged over the last 5 pictures on its place of the line
MOVE = 1.0                                                             # the train must have moved 1 x the place tolerance while the track stayed
FOOT = 1.2                                                             # foot = 1.2 patch heights below the top of the lowest patch row (DEV ranges)
BAND_W, ONE = 1.70, (0.7, 1.3)                                         # rail-mask band width (m) and its one-track tolerance


def geometry(g):
    """per strip row (row 0 = far): picture row, px per metre; and the number of patch rows"""
    vh, F, FF = g['V_H'], g['F_PX'], g['F_FOOT']; cam = FF / F; v0 = 717.0; smax = F * (v0 - vh) / FF; nr = int(cam * RES * np.log(smax / S_MIN)) // P
    i = np.arange(nr * P)[::-1]; v = vh + (v0 - vh) * np.exp(-i / (cam * RES)); return v, F * (v - vh) / FF, nr


def runs(row):
    d = np.diff(np.concatenate(([0], row.astype(np.int8), [0]))); return list(zip(np.nonzero(d == 1)[0], np.nonzero(d == -1)[0]))      # [a, b)


def our_run(m, u, v, wb):
    """the run of row v that holds u, else the nearest within one band width; None if there is none"""
    v = int(round(v))
    if not 0 <= v < m.shape[0]: return None
    a0, b0 = int(max(0, u - 4 * wb)), int(min(m.shape[1], u + 4 * wb + 1)); best = None
    for a, b in runs(m[v, a0:b0]):
        a, b = a + a0, b + a0; d = 0.0 if a <= u < b else min(abs(u - a), abs(u - b))
        if d <= wb and (best is None or d < best[0]): best = (d, a, b)
    return best and (best[1], best[2])


def centre_line(m, vh, u0, k):
    """our track's centre per row (NaN where the mask does not show one whole track), followed from the bottom row up.
    k = F_PX / F_FOOT. Starts at the one-track-wide run nearest to u0 in the lowest rows."""
    H, W = m.shape; u = np.full(H, np.nan); c = None; lost = 0
    for v in range(H - 2, int(vh) + 4, -1):
        wb = BAND_W * k * (v - vh)
        if wb < 3: break
        if c is None:
            cand = [(abs(0.5 * (a + b) - u0), 0.5 * (a + b)) for a, b in runs(m[v]) if ONE[0] * wb <= b - a <= ONE[1] * wb and abs(0.5 * (a + b) - u0) < 1.5 * wb and a > 0 and b < W]
            if cand: c = min(cand)[1]; u[v] = c
            continue
        r = our_run(m, c, v, wb)
        if r is not None and ONE[0] * wb <= r[1] - r[0] <= ONE[1] * wb and abs(0.5 * (r[0] + r[1]) - c) <= max(2.0, 0.25 * wb): c = 0.5 * (r[0] + r[1]); u[v] = c; lost = 0
        elif r is not None and r[1] - r[0] > ONE[1] * wb and r[0] <= c < r[1]:                    # merged with a branch: keep our side, not marked as one track
            lost += 1; c = float(np.clip(c, r[0] + 0.5 * wb, r[1] - 0.5 * wb)) if r[1] - r[0] >= wb else c
        else: lost += 1
        if lost > max(12, 0.5 * k * (v - vh) * 4): c = None; lost = 0                             # more than about 4 m of line without one whole track: start again
    return u


def centre(m, g):
    """our track's centre per picture row from a rail mask (bool), carried through holes and merged switch parts; None if there is no track"""
    uc = centre_line(m, g['V_H'], g['U_VP'], g['F_PX'] / g['F_FOOT']); ok = np.isfinite(uc)
    if ok.sum() < 20: return None
    idx = np.arange(len(uc)); return np.interp(idx, idx[ok], uc[ok]).astype(np.float32)


def strip(im, uc, g, geo):
    v, s, nr = geo; u = np.interp(v, np.arange(len(uc)), uc); x = (np.arange(NC * P) - NC * P / 2 + 0.5) / RES
    mx = (u[:, None] + x[None, :] * s[:, None]).astype(np.float32); my = np.repeat(v[:, None], NC * P, 1).astype(np.float32)
    return cv2.remap(im, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)


def llr(T, zs, n, q=None):
    """evidence term of a confirmed strip track: logistic fit T (out/step18/llr18_v3.json, external DEV; balanced classes, so a log-likelihood
    ratio) on (mean Z capped at 15, ln pictures seen capped at 100, k-NN 'a thing' share), capped at +-2.5"""
    f = (min(float(zs), 15.0), math.log(min(max(float(n), 1.0), 100.0))) + ((float(q),) if len(T['w']) == 3 and q is not None else ())
    return float(np.clip(sum(w * x for w, x in zip(T['w'], f)) + T['b'], -2.5, 2.5))
