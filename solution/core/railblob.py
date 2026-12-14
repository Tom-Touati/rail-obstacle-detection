"""v26: where our own rail must be, where it is missing, and one blob per thing that hides it.

  expected rail = the track anchored under the train, continued with a curvature map kept along the line (TrackMap)
  seen rail     = expected AND the network's rail mask
  blob          = a connected piece of expected rail that is not seen, one per object (missing_blobs)
  BlobTracks    = the same blob over several frames, at a fixed place on the ground (Kalman filter along the line)

Everything is causal and uses the calibrated camera (params.py). Positions are metres ahead of the camera (Z) and metres right of the track
centre (lat). Settings: amendment 3 (geometry) and part B (blobs), eval/out/v26_prereg_*.md."""
import json
import math
import os

import cv2
import numpy as np

import params as P

HERE = os.path.dirname(os.path.abspath(__file__))

# ---- expected rail (amendment 3) ----
RATE = 1.0 / 100000.0    # near curvature may change by this much per metre travelled
GAIN = 5.0               # a second, far curvature needs this many score points (100 x share of rows)
W_DK = 30.0              # penalty points for a curvature change of 1/500 per m
PEN_CAP = 15.0           # B3: the penalty for a curvature change never exceeds this many points (a tight curve is allowed if the rail shows it very clearly)
DK_DS = 1.0 / 30000.0    # beyond the last rail seen, the curvature can change by this much per metre (60 m transition into a 500 m curve)
Z_NEAR = 60.0            # rows nearer than this fit the near curvature
BREAKS = (40.0, 70.0, 100.0)
FAR_GAIN = 0.3           # share of an accepted far curvature that enters the map per frame
Z_CAP = 200.0            # nothing is judged beyond this
Z_FIT = 200.0            # rows out to here take part in the fit
HOLD_M = 0.05            # v26b: below this travel since the last frame the train stands
CELL = 5.0               # m, cell of the curvature map
PLAUS = 3.0              # curvatures within this many points of the chosen one are still plausible
CAP_NEW, CAP_SEEN = 1.0 / 500.0, 1.0 / 40000.0    # largest plausible curvature error where the track was never / already seen
DZ = 2.5
_zg = np.arange(0.0, 420.0, DZ)
_g = np.sinh(np.linspace(-1, 1, 201) * 6.0) / math.sinh(6.0)
GRID = _g / 80.0         # curvature changes, fine near 0, up to 1/80
pen = lambda dk: np.minimum(W_DK * np.abs(dk) * 500.0, PEN_CAP)


def _ins_curvature(rows, t, win=2000):
    """curvature under the train from the heading change of the last 2 s (1/m, + = to the right); rows = [(t_ms, heading_rad, speed)]"""
    sel = [r for r in rows if t - win <= r[0] <= t]
    if len(sel) < 5 or sel[-1][0] - sel[0][0] < 1000:
        return None
    ds = sum(0.5 * (a[2] + b[2]) * (b[0] - a[0]) / 1000.0 for a, b in zip(sel[:-1], sel[1:]))
    return (sel[-1][1] - sel[0][1]) / ds if ds > 3.0 else None


def double_integral(k, dz=DZ):
    """position from curvature on the grid _zg (zero position and heading at the train)"""
    th = np.concatenate([[0.0], np.cumsum(0.5 * (k[1:] + k[:-1]) * dz)])
    return np.concatenate([[0.0], np.cumsum(0.5 * (th[1:] + th[:-1]) * dz)])


class TrackMap:
    """curvature of our own track as a function of the odometer position"""

    def __init__(self, anchor, k_prior=0.0):
        self.x0, self.th = anchor
        self.k = {}                      # cell -> curvature
        self.n = {}                      # cell -> number of frames in which the rail was well seen there
        self.odo = None
        self.k_prior = k_prior
        self.reach = []                  # how far the mask went in the last frames (m)

    def profile(self, odo):
        """curvature on the grid ahead of the train, and the largest plausible error of it"""
        cells = np.floor((odo + _zg) / CELL).astype(int)
        if not self.k:
            return np.full(len(_zg), self.k_prior), np.full(len(_zg), CAP_NEW)
        ks = sorted(self.k); arr = np.array(ks)
        ix = np.clip(np.searchsorted(arr, cells), 0, len(arr) - 1)
        lo = np.clip(ix - 1, 0, len(arr) - 1)
        use = np.where(np.abs(arr[lo] - cells) < np.abs(arr[ix] - cells), lo, ix)
        v = np.array([self.k[c] for c in ks])[use]
        cap = np.array([CAP_SEEN if self.n.get(int(c), 0) >= 3 else CAP_NEW for c in cells])
        return v, cap


class Axis:
    pass


def _score(m, cs, ys, Z, x):
    """x: (candidates, rows) centre in m -> points per row: share of the two edges on the mask border + share of the band seen (0..2)"""
    W = m.shape[1]
    pxm = P.F_PX / Z[None, :]
    u = P.U_VP + x * pxm
    h = 0.5 * P.RAIL_BAND_W * pxm
    y = ys[None, :]
    sc = 0.0
    for s in (-1, 1):
        e = u + s * h
        i = np.clip(np.round(e - s * 0.12 * pxm).astype(int), 0, W - 1)
        o = np.clip(np.round(e + s * 0.18 * pxm).astype(int), 0, W - 1)
        sc = sc + 0.5 * (m[y, i] & ~m[y, o])
    a, b = np.clip(np.round(u - h).astype(int), 0, W), np.clip(np.round(u + h).astype(int), 0, W)
    cov = (cs[y, b] - cs[y, a]) / np.maximum(b - a, 1)
    return sc + cov, cov


def _plausible(S, i, drop):
    lo = hi = i
    while lo > 0 and S[lo - 1] >= S[i] - drop:
        lo -= 1
    while hi < len(S) - 1 and S[hi + 1] >= S[i] - drop:
        hi += 1
    return lo, hi


def fit(rail, tm, odo, v_h=None, k_ins=None):
    """One frame: update the track map (tm) and return the expected rail."""
    m = rail.astype(bool)
    H, W = m.shape
    G_ = GRID
    v_h = P.V_H if v_h is None else v_h
    cs = np.pad(np.cumsum(m, 1, dtype=np.int32), ((0, 0), (1, 0)))
    ys = np.arange(int(v_h) + 12, H, 2)
    Z = P.F_TIMES_H / (ys - v_h)
    sel = Z < Z_FIT
    ys, Z = ys[sel], Z[sel]
    first = tm.odo is None
    ds = 0.0 if first else max(0.0, odo - tm.odo)
    hold = not first and ds < HOLD_M      # the train stands: nothing new about the line, so it is not moved by what passes in front of it
    kprof, cap = tm.profile(odo)
    base = tm.x0 + tm.th * _zg + double_integral(kprof)
    xb = np.interp(Z, _zg, base)
    near = Z < Z_NEAR
    # 1. near correction d0 (uniform change of curvature)
    s0, _ = _score(m, cs, ys[near], Z[near], xb[near][None, :] + G_[:, None] * Z[near][None, :] ** 2 / 2)
    S = 100.0 * s0.mean(1) - pen(G_)
    if k_ins is not None:
        S = S - 0.5 * pen(kprof[0] + G_ - k_ins)
    d0 = float(G_[int(np.argmax(S))])
    if not first:
        lim = 0.0 if hold else RATE * max(ds, 0.1)
        d0 = float(np.clip(d0, -lim, lim))
    xb = xb + d0 * Z ** 2 / 2
    # 2. far correction d1 beyond a break, only with clear support
    best = None
    spread = np.zeros((2, len(_zg)))
    i0 = int(np.argmin(np.abs(G_)))
    cands = []
    for zb in BREAKS:
        far = Z >= zb
        if far.sum() < 12:
            continue
        ramp = np.maximum(0.0, Z[far] - zb) ** 2 / 2
        s1, _ = _score(m, cs, ys[far], Z[far], xb[far][None, :] + G_[:, None] * ramp[None, :])
        S1 = 100.0 * s1.mean(1) - pen(G_)
        j = int(np.argmax(S1))
        g = (S1[j] - S1[i0]) * far.sum()
        cands.append((zb, S1, j))
        if S1[j] - S1[i0] >= GAIN and (best is None or g > best[0]):
            best = (g, zb, float(G_[j]))
    d1, zb1 = (best[2], best[1]) if (best and not hold) else (0.0, None)
    k_new = kprof + d0
    if d1:
        k_new = k_new + np.where(_zg >= zb1, d1, 0.0)
        xb = xb + d1 * np.maximum(0.0, Z - zb1) ** 2 / 2
    # 3. how far off could the far part still be
    for zb, S1, j in cands:
        c = j if (d1 and zb == zb1) else i0
        lo, hi = _plausible(S1, c, PLAUS)
        r = np.maximum(0.0, _zg - zb) ** 2 / 2
        spread[0] = np.maximum(spread[0], (G_[c] - G_[lo]) * r); spread[1] = np.maximum(spread[1], (G_[hi] - G_[c]) * r)
    sig = np.minimum(np.maximum(spread[0], spread[1]), double_integral(cap))
    # 4. enter the map
    _, cov = _score(m, cs, ys, Z, xb[None, :])
    cov = cov[0]
    seen_to = float(Z[cov > 0.5].max()) if (cov > 0.5).any() else 0.0
    z0 = max([seen_to] + [c * CELL + CELL - odo for c, n in tm.n.items() if n >= 3 and 0 < c * CELL - odo < Z_FIT]) if seen_to else 0.0
    if z0 > 10.0:                              # beyond the last rail ever seen: position there + its slope + the fastest transition
        s0_ = float(np.interp(z0, _zg, sig)); d_ = np.maximum(0.0, _zg - z0)
        sig = np.minimum(sig, np.where(_zg > z0, s0_ * (1 + 2 * d_ / z0) + DK_DS * d_ ** 3 / 6, 1e9))
    cell = np.floor((odo + _zg) / CELL).astype(int)
    for c in np.unique(cell[_zg <= max(seen_to, Z_NEAR)]):
        ix = np.nonzero(cell == c)[0]
        upd = d0 + (FAR_GAIN * d1 if (d1 and _zg[ix[0]] >= zb1) else 0.0)
        tm.k[int(c)] = float(kprof[ix].mean() + upd)
        zz = (Z >= _zg[ix[0]]) & (Z < _zg[ix[0]] + CELL)
        if zz.any() and cov[zz].mean() > 0.7:
            tm.n[int(c)] = tm.n.get(int(c), 0) + 1
    tm.odo = odo
    ax = Axis()
    ax.v_h, ax.H, ax.W = v_h, H, W
    d = np.maximum(np.arange(H, dtype=float) - v_h, 1.0)
    ax.Z = P.F_TIMES_H / d
    path = tm.x0 + tm.th * _zg + double_integral(k_new)
    ax.x = np.interp(ax.Z, _zg, path)
    ax.u = P.U_VP + ax.x * P.F_PX / ax.Z
    ax.sig = np.interp(ax.Z, _zg, sig)
    ax.half = 0.5 * P.RAIL_BAND_W - EDGE_M - ax.sig
    ax.judged = (ax.Z <= Z_CAP) & (np.arange(H) > v_h + 10) & (ax.half >= 0.25 * P.RAIL_BAND_W) & (P.RAIL_BAND_W * P.F_PX / ax.Z >= MIN_BAND_PX)
    ax.d0, ax.d1, ax.zb1, ax.seen_to = d0, d1, zb1, seen_to
    ax.path, ax.odo = path, odo
    return ax


MIN_BAND_PX = 30.0       # the band is at least this wide where it is judged (a-priori; 264 m in our camera, so Z_CAP decides there)
EDGE_M = 0.10            # the outer 10 cm of the band are not judged (edge of the mask jitters)


# ---- blobs (part B) ----
SCORE_MIN = 0.024                        # B6: at most 1 false blob per 100 clear DEV frames
LAT = np.arange(-0.85, 0.8501, 0.05)     # m across the track
MIN_W_M, MIN_ROWS = 0.10, 3              # a missing piece is at least this wide (m across) and this many image rows high
LEG_GAP_M = 1.0                          # two feet at the same distance that together are narrower than this are one object
SEEN_P = 0.8                             # B4: rail counts as seen from this probability on
LEGS = 0.35                              # v26d: the network often leaves out the legs: the hole may start up to a third of a person's height below the body
MERGE_LOW_M = 0.5                        # two pieces that join less than this above their feet are one object
GAP_ROWS = 2                             # seen rows allowed inside one blob
ENDS_SHARE = 0.85                        # the whole band is missing (share of the judged width)
INNER_M = 0.15                           # B2: the blob score counts only what is missing at least this far inside the judged edge
END_WIN = 12                             # B5: an end of the rail that stays at one place on the ground for 12 frames is an object
END_TOL = 0.25                           # the mask may end this much nearer than usual before it counts as hidden


def rectify(rail_prob, ax):
    """rail probability (0..1) on (image row, metres across); nan where the row or the position is not judged"""
    H, W = rail_prob.shape
    rows = np.nonzero(ax.judged)[0]
    u = ax.u[rows, None] + LAT[None, :] * (P.F_PX / ax.Z[rows])[:, None]
    ui = np.round(u).astype(int)
    ok = (ui >= 0) & (ui < W) & (np.abs(LAT)[None, :] <= ax.half[rows, None])
    q = np.full((H, len(LAT)), np.nan, np.float32)
    val = rail_prob[rows[:, None], np.clip(ui, 0, W - 1)].astype(np.float32)
    val = val / 255.0 if rail_prob.dtype == np.uint8 else val
    q[rows] = np.where(ok, val, np.nan)
    return q


def shifted_rows(rail, ax):
    """rows in which one uninterrupted piece of rail mask, 0.85-1.25 of a track wide, covers at least half of the band"""
    out = np.zeros(ax.H, bool)
    for v in np.nonzero(ax.judged)[0]:
        k = P.F_PX / ax.Z[v]; wb = P.RAIL_BAND_W * k
        a, b = int(max(0, ax.u[v] - 1.5 * wb)), int(min(ax.W, ax.u[v] + 1.5 * wb))
        d = np.diff(np.concatenate(([0], rail[v, a:b].astype(np.int8), [0]))); s, e = np.nonzero(d == 1)[0] + a, np.nonzero(d == -1)[0] + a
        for i, j in zip(s, e):
            if 0.85 * wb <= j - i <= 1.25 * wb and min(j, ax.u[v] + wb / 2) - max(i, ax.u[v] - wb / 2) >= 0.5 * wb:
                out[v] = True
    return out


class _Lab:
    __slots__ = ('rows', 'id')

    def __init__(self, i):
        self.id = i; self.rows = {}       # image row -> (first, last) position across


def _same_object(a, b, Z, r_now=None, comp=None):
    """two pieces that meet further up: legs of one body (same foot distance, narrow together), or a crumb of the mask"""
    fa, fb = max(a.rows), max(b.rows)
    if min(len(a.rows), len(b.rows)) < MIN_ROWS:
        return True
    za, zb = Z[fa], Z[fb]
    near = max(za, zb) - min(za, zb) <= max(2.0, 0.08 * max(za, zb), 8.0 * max(za, zb) ** 2 / P.F_TIMES_H)
    r = min(fa, fb)
    xa, xb = a.rows.get(r) or a.rows[min(a.rows, key=lambda q: abs(q - r))], b.rows.get(r) or b.rows[min(b.rows, key=lambda q: abs(q - r))]
    span = (max(xa[1], xb[1]) - min(xa[0], xb[0]) + 1) * 0.05 * min(za, zb) / Z[r]
    if comp is not None and not near:                            # both pieces lie on one body in the other labels (a walking person's feet)
        ca, cb = comp(a), comp(b)
        near = ca is not None and ca == cb
    low = r_now is not None and (min(fa, fb) - r_now) * min(za, zb) / P.F_PX <= MERGE_LOW_M      # they join right above the ground: a bicycle, not two people
    return near and (span <= LEG_GAP_M or low)


def label_regions(miss, Z, comp=None):
    """Connected missing pieces, grown from the train outwards. Pieces with separate feet that only meet further up (behind a body) stay separate."""
    rows = np.nonzero(miss.any(1))[0][::-1]
    act, done, nid = [], [], 0
    minw = int(round(MIN_W_M / 0.05))
    for v in rows:
        d = np.diff(np.concatenate(([0], miss[v].astype(np.int8), [0])))
        runs = [(int(s), int(e) - 1) for s, e in zip(np.nonzero(d == 1)[0], np.nonzero(d == -1)[0]) if e - s >= minw]
        keep = []
        for a in act:
            (keep if min(a.rows) - v <= GAP_ROWS + 1 else done).append(a)
        act = keep
        for s, e in runs:
            hit = []
            for a in act:
                last = a.rows[min(a.rows)]
                if min(a.rows) > v and last[0] <= e + 1 and last[1] >= s - 1:
                    hit.append(a)
            if not hit:
                n = _Lab(nid); nid += 1; n.rows[v] = (s, e); act.append(n); continue
            hit.sort(key=lambda a: -max(a.rows))
            groups = []
            for a in hit:                              # join what is one object, keep the rest apart
                for g in groups:
                    if _same_object(g, a, Z, v, comp):
                        for r, x in a.rows.items():
                            g.rows[r] = (min(g.rows[r][0], x[0]), max(g.rows[r][1], x[1])) if r in g.rows else x
                        act.remove(a)
                        break
                else:
                    groups.append(a)
            if len(groups) == 1:
                groups[0].rows[v] = (s, e); continue
            groups.sort(key=lambda a: sum(a.rows[min(a.rows)]))
            cut = [s]
            for a, b in zip(groups[:-1], groups[1:]):
                cut.append(int(np.clip((a.rows[min(a.rows)][1] + b.rows[min(b.rows)][0]) / 2 + 1, s, e)))
            cut.append(e + 1)
            for a, c0, c1 in zip(groups, cut[:-1], cut[1:]):
                if c1 > c0:
                    a.rows[v] = (c0, c1 - 1)
    return [a for a in done + act if len(a.rows) >= MIN_ROWS]


def _foot_row(q, b, reg):
    """v26b: the foot is where the dip has reached half of its depth; its outer rim (the network's blur) lies a few rows nearer"""
    low = [x for r, x in reg.items() if r >= b - 2]; i, j = min(x[0] for x in low), max(x[1] for x in low)
    rows = np.arange(max(0, b - 12), b + 1); p = np.nanmean(np.where(np.isfinite(q[rows][:, i:j + 1]), q[rows][:, i:j + 1], 1.0), 1); half = 0.5 * (1.0 + p.min()); k = np.nonzero(p < half)[0]
    return float(rows[k.max()]) if len(k) else float(b)


def missing_blobs(rail_prob, ax, tm, labels, thing_lut):
    """One dict per separate missing piece of expected rail:
       z_foot, z_end (m), lat (m, middle at the foot), w_m (width of the object), h_m (height; a lower bound if open_top), area_m2 (silhouette inside the band),
       share (part of the judged band that is missing), depth (how clearly the network says 'not rail'), kind: 'blob' | 'mask ends' | 'behind nearer body'."""
    q = rectify(rail_prob, ax)
    Z, H = ax.Z, ax.H
    valid = np.isfinite(q)
    miss = valid & (np.nan_to_num(q, nan=1.0) < SEEN_P)
    shifted = shifted_rows(rail_prob >= 128, ax)      # B1: a row that shows one whole track width, only shifted, hides nothing
    nval = valid.sum(1)
    seen_share = np.where(nval > 0, (valid & ~miss).sum(1) / np.maximum(nval, 1), np.nan)
    s = np.nonzero(np.nan_to_num(seen_share) >= 0.5)[0]
    reach = float(Z[s.min()]) if len(s) else 0.0                 # furthest place where half of the band is seen
    usual = float(np.median([r for _, r in tm.reach[-30:]])) if len(tm.reach) >= 5 else None
    fixed = ground_fixed(tm.reach[-END_WIN:] + [(tm.odo, reach)])
    out = []
    _, cc = cv2.connectedComponents(thing_lut[labels].astype(np.uint8), connectivity=8)

    def comp(a):
        """the segmenter piece a region lies on"""
        ids = []
        for r, (i, j) in list(a.rows.items())[::max(1, len(a.rows) // 12)]:
            u = int(round(ax.u[r] + 0.5 * (LAT[i] + LAT[j]) * P.F_PX / ax.Z[r]))
            if 0 <= u < ax.W:
                ids.append(int(cc[r, u]))
        v, n = np.unique(ids, return_counts=True) if ids else ([0], [0])
        return int(v[np.argmax(n)]) if len(ids) and v[np.argmax(n)] > 0 else None
    for a in label_regions(miss, Z, comp):
        rr = np.array(sorted(a.rows)); x0 = np.array([a.rows[r][0] for r in rr]); x1 = np.array([a.rows[r][1] for r in rr])
        b, t = int(rr.max()), int(rr.min())
        fr = _foot_row(q, b, a.rows); zf = P.F_FOOT / max(3.0, fr + 0.5 - ax.v_h); zb = float(Z[b])
        sc = zb / Z[rr]                                          # metres at the object per metre at the ground row
        w = (x1 - x0 + 1) * 0.05 * sc
        area = float((w * zb / P.F_PX).sum())
        foot = rr >= b - max(2, int(0.25 * (b - t + 1)))
        share = float(np.mean((x1 - x0 + 1)[foot] / np.maximum(nval[rr][foot], 1)))
        full = float(np.mean((x1 - x0 + 1) / np.maximum(nval[rr], 1)))
        open_top = t <= int(np.nonzero(ax.judged)[0].min()) + 2 or float(Z[t]) >= reach
        depth = float(np.mean([1.0 - np.nanmean(q[r, i:j + 1]) for r, i, j in zip(rr, x0, x1)]))
        lim = ax.half[rr] - INNER_M                              # silhouette away from the edge of the band
        inner = float((np.maximum(0.0, np.minimum(LAT[x1] + .025, lim) - np.maximum(LAT[x0] - .025, -lim)) * sc * zb / P.F_PX).sum())
        if shifted[rr].mean() >= 0.5 and min((np.abs(LAT[x0]) + .03 >= ax.half[rr]).mean() + (np.abs(LAT[x1]) + .03 >= ax.half[rr]).mean(), 1.0) >= 0.5:
            continue                                             # touches the edge, and the whole track is visible beside it: the line is off, nothing is hidden
        w_, h_ = float(np.percentile(w, 90)), float(P.CAM_H * (1 - zb / Z[t]))
        score = inner * math.sqrt(depth) * min(1.0, 3.0 * w_ / max(h_, 0.01))       # silhouette x how clear the dip is, less for long thin slivers along the rail
        c = dict(foot_row=fr, score=score, r0=t, r1=b, rows=len(rr), z_foot=float(zf), z_end=float(Z[t]), lat=float(np.mean(LAT[x0[foot]] + LAT[x1[foot]]) / 2),
                 lat0=float(LAT[x0[foot]].min()), lat1=float(LAT[x1[foot]].max()), w_m=w_, h_m=h_,
                 area_m2=area, share=share, full=full, depth=depth, open_top=bool(open_top), foot_cut=bool(b >= H - 2), sig=float(ax.sig[b]), kind='blob', body=None, reg=a.rows)
        # the mask simply ends: nothing seen further out over the whole width, about where it usually ends
        if open_top and full >= ENDS_SHARE and zb >= 0.97 * reach and (usual is None or zb >= (1 - END_TOL) * usual) and not fixed:
            c['kind'] = 'mask ends'
        c.update(_body(c, ax, labels, thing_lut, rr, x0, x1))
        out.append(c)
    tm.reach.append((tm.odo, reach)); del tm.reach[:-60]
    return out, dict(reach=reach, usual=usual, fixed=fixed, q=q)


def ground_fixed(h):
    """the place where the rail stops being seen stays at one spot on the line while the train moves (an object), instead of keeping its distance (the limit of the mask)"""
    if len(h) < 8 or h[-1][0] - h[0][0] < 8.0:
        return False
    o, r = np.array(h).T
    k = np.median([(r[j] - r[i]) / (o[j] - o[i]) for i in range(len(h)) for j in range(i + 1, len(h)) if o[j] - o[i] > 4.0])      # robust slope
    return bool(-1.5 <= k <= -0.5 and np.median(np.abs((o + r) - np.median(o + r))) <= max(2.0, 4.0 * r[-1] ** 2 / P.F_TIMES_H))


def _body(c, ax, labels, lut, rr, x0, x1):
    """what the network's other labels say inside the missing piece; a body whose foot is clearly nearer than the piece hides it from the side"""
    W = labels.shape[1]
    k = P.F_PX / ax.Z[rr]
    xc = np.clip(np.round(ax.u[rr] + 0.5 * (LAT[x0] + LAT[x1]) * k).astype(int), 0, W - 1)
    on = lut[labels[rr, xc]]
    share = float(np.mean(on))
    res = dict(body=round(share, 2))
    if share >= 0.5 and not c['foot_cut']:
        v, u = int(rr[on].max()), int(xc[on][np.argmax(rr[on])])
        far = v
        while far + 1 < labels.shape[0] and lut[labels[far + 1, max(0, u - 2):u + 3]].any():       # follow the body down
            far += 1
        if far - c['r1'] > 2 * P.HORIZON_SD_PX + P.GRADE_TOL_PX and P.F_FOOT / (far - ax.v_h) < 0.85 * c['z_foot']:
            res.update(kind='behind nearer body', z_body=float(P.F_FOOT / (far - ax.v_h)))
    return res


class BlobTracks:
    """Blobs tracked along the rail with a Kalman filter (harness step 1). A track is one point on the line (the object stands still): state = its
    place s, variance P. Each hole is a measurement s = odometer + foot distance with the foot-row error of the calibration (ROWS rows, twice that
    while the horizon jumps) turned into metres. Holes and tracks are paired by the smallest normalised distance first (each at most once; gate 3
    sigma and 0.6 m across). A track lives COAST pictures without a hole; once steady it stays steady while seen in HOLD of the last WIN pictures.
    Nothing here was fitted; the numbers are the calibration's and v26d's own."""
    MOVE_MIN = 2.0                  # v26b: the train must have moved this far while the blob stayed at its place
    WIN, NEED = 10, 6               # seen in NEED of the last WIN pictures
    JUMP_PX, JUMP_WIN = 4.0, 15     # v26d: while the horizon is more than this off its median of the last 3 s, no distance is measured
    FIX_N, SPREAD = 5, 0.03         # v26d: a place needs 5 measurements that agree within 3 % (at least 2 m)
    ROWS, Q, GATE2, COAST, HOLD = 4.0, 0.02, 9.0, 15, 2

    def __init__(self):
        self.tr, self.nid, self.frame, self.vh = [], 0, 0, []

    def update(self, blobs, odo, v_h, H):
        """adds to every usable blob: tid, hits (pictures of the last WIN it was seen in), steady, s (its place on the line), placed"""
        self.frame += 1
        self.vh = (self.vh + [v_h])[-self.JUMP_WIN:]
        calm = abs(v_h - float(np.median(self.vh))) <= self.JUMP_PX
        edge = 1.1 * P.F_FOOT / max(5.0, H - v_h)                          # nearer than this the foot is below the picture
        for t in self.tr: t['P'] += self.Q                                 # a still object: only a little process noise
        bl = [b for b in blobs if b['kind'] in ('blob', 'mask ends')]; cand = []
        for j, b in enumerate(bl):
            z = max(b['z_foot'], 1.0); r = (self.ROWS * (1.0 if calm else 2.0) * z * z / P.F_FOOT) ** 2; m = odo + b['z_foot']
            for k, t in enumerate(self.tr):
                if abs(t['h'][-1][2] - b['lat']) > 0.6: continue
                if b['foot_cut']:
                    if t['fix'] is not None and t['s'] - odo < edge: cand.append((0.0, j, k))
                    continue
                d2 = (m - t['s']) ** 2 / (t['P'] + r)
                if d2 <= self.GATE2: cand.append((d2, j, k))
        pair, uj, uk = {}, set(), set()
        for d2, j, k in sorted(cand):
            if j not in uj and k not in uk: pair[j] = k; uj.add(j); uk.add(k)
        for j, b in enumerate(bl):
            z = max(b['z_foot'], 1.0); r = (self.ROWS * (1.0 if calm else 2.0) * z * z / P.F_FOOT) ** 2; m = odo + b['z_foot']
            if j in pair: t = self.tr[pair[j]]
            else:
                if b['foot_cut'] or not calm or b['kind'] == 'mask ends': continue      # nothing starts from a cut foot, a horizon jump or where the mask just ends
                t = dict(id=self.nid, h=[], s=m, P=r, n=0, fix=None, o0=odo, steady=False, last=m); self.nid += 1; self.tr.append(t)
            if b['kind'] == 'mask ends':
                if len(t['h']) < 4: continue
                b['kind'] = 'blob'
            t['h'] = [h for h in t['h'] + [(self.frame, m, b['lat'], b['w_m'], b.get('score', 0.0), odo)] if h[0] > self.frame - self.WIN]
            if calm and not b['foot_cut'] and j in pair or j not in pair:
                if j in pair:
                    k_ = t['P'] / (t['P'] + r); t['s'] += k_ * (m - t['s']); t['P'] *= (1 - k_)
                t['n'] += 1; t['last'] = m
                if t['fix'] is None and t['n'] >= self.FIX_N and math.sqrt(t['P']) <= max(2.0, self.SPREAD * z) / 2: t['fix'] = (t['s'], z)
            if t['fix'] is not None: t['fix'] = (t['s'], z)
            n = len(t['h']); t['steady'] = t['fix'] is not None and odo - t['o0'] >= self.MOVE_MIN and (n >= self.NEED or (t['steady'] and n >= self.HOLD))
            b.update(tid=t['id'], hits=n, steady=t['steady'], s=t['s'], placed=t['fix'] is not None)
        self.tr = [t for t in self.tr if t['h'] and t['h'][-1][0] > self.frame - self.COAST]


class BlobLayer:
    """What the core uses: the expected rail of each picture (ax), its missing-rail blobs (blobs) and their tracks (bt)."""

    def __init__(self, thing_lut, person_lut):
        a = json.load(open(os.path.join(HERE, 'anchor.json'), encoding='utf-8'))
        self.tm, self.bt = TrackMap((a['x0_m'], a['theta_rad'])), BlobTracks()
        self.lut, self.plut, self.ins, self.blobs, self.ax = thing_lut, person_lut, [], [], None

    def on_ins(self, s):
        h = math.radians(float(s['heading_deg']))
        if self.ins:
            h = self.ins[-1][1] + (h - self.ins[-1][1] + math.pi) % (2 * math.pi) - math.pi
        self.ins.append((int(s['time_ms']), h, float(s['speed_mps']))); del self.ins[:-400]

    def frame(self, labels, rail, v_h, odo, t_exp):
        self.ax = fit(rail >= 128, self.tm, odo, v_h=v_h, k_ins=_ins_curvature(self.ins, t_exp))
        bl, _ = missing_blobs(rail, self.ax, self.tm, labels, self.lut)
        self.bt.update(bl, odo, v_h, labels.shape[0])
        self.blobs = [b for b in bl if b['kind'] == 'blob' and 'tid' in b and b['score'] >= SCORE_MIN]
        for b in self.blobs:
            r = sorted(b['reg'])[::max(1, len(b['reg']) // 10)]
            u = [int(np.clip(self.ax.u[q] + 0.5 * (LAT[b['reg'][q][0]] + LAT[b['reg'][q][1]]) * P.F_PX / self.ax.Z[q], 0, self.ax.W - 1)) for q in r]
            b['person'] = float(np.mean(self.plut[labels[r, u]]))
            q = [x for x in b['reg'] if x >= b['r1'] - max(2, len(b['reg']) // 5)]; k = P.F_PX / self.ax.Z                # columns of its foot
            b['x0'], b['x1'] = float(min(self.ax.u[x] + (LAT[b['reg'][x][0]] - .025) * k[x] for x in q)), float(max(self.ax.u[x] + (LAT[b['reg'][x][1]] + .025) * k[x] for x in q))
        return self.blobs

    @staticmethod
    def on_body(b, c):
        x0, x1 = c['u'] - c['w'] / 2, c['u'] + c['w'] / 2
        return min(b['x1'], x1) - max(b['x0'], x0) >= 0.5 * min(b['x1'] - b['x0'], x1 - x0) and c['top'] <= b['r1'] and b['r0'] <= c['v'] + 2 and b['r1'] - c['v'] <= max(6.0, LEGS * P.F_PX * P.PERSON_H_M / max(c['Z'], 1.0))
