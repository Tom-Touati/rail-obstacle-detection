"""v26: where our own rail must be, where it is missing, and one blob per thing that hides it.

  expected rail = the track anchored under the train, continued with a curvature map kept along the line (TrackMap)
  seen rail     = expected AND the network's rail mask
  blob          = a connected piece of expected rail that is not seen, one per object (missing_blobs)
  BlobTracks    = the same blob over several frames, at a fixed place on the ground

Everything is causal and uses the calibrated camera (params.py). Positions are metres ahead of the camera (Z) and metres right of the track
centre (lat). Settings: amendment 3 (geometry) and part B (blobs), eval/out/v26_prereg_*.md."""
import json
import math
import os

import numpy as np

import params as P

HERE = os.path.dirname(os.path.abspath(__file__))

# ---- expected rail (amendment 3) ----
RATE = 1.0 / 100000.0    # near curvature may change by this much per metre travelled
GAIN = 5.0               # a second, far curvature needs this many score points (100 x share of rows)
W_DK = 30.0              # penalty points for a curvature change of 1/500 per m
Z_NEAR = 60.0            # rows nearer than this fit the near curvature
BREAKS = (40.0, 70.0, 100.0)
FAR_GAIN = 0.3           # share of an accepted far curvature that enters the map per frame
Z_CAP = 200.0            # nothing is judged beyond this
CELL = 5.0               # m, cell of the curvature map
PLAUS = 3.0              # curvatures within this many points of the chosen one are still plausible
CAP_NEW, CAP_SEEN = 1.0 / 500.0, 1.0 / 8000.0     # largest plausible curvature error where the track was never / already seen
DZ = 2.5
_zg = np.arange(0.0, Z_CAP + 60.0, DZ)
_g = np.sinh(np.linspace(-1, 1, 161) * 6.0) / math.sinh(6.0)
GRID = np.sort(np.concatenate([_g / 200.0]))      # curvature changes, fine near 0, up to 1/200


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

    def copy(self):
        c = TrackMap((self.x0, self.th), self.k_prior)
        c.k, c.n, c.odo, c.reach = dict(self.k), dict(self.n), self.odo, list(self.reach)
        return c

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
    v_h = P.V_H if v_h is None else v_h
    cs = np.pad(np.cumsum(m, 1, dtype=np.int32), ((0, 0), (1, 0)))
    ys = np.arange(int(v_h) + 12, H, 2)
    Z = P.F_TIMES_H / (ys - v_h)
    sel = Z < Z_CAP
    ys, Z = ys[sel], Z[sel]
    first = tm.odo is None
    ds = 0.0 if first else max(0.0, odo - tm.odo)
    kprof, cap = tm.profile(odo)
    base = tm.x0 + tm.th * _zg + double_integral(kprof)
    xb = np.interp(Z, _zg, base)
    near = Z < Z_NEAR
    # 1. near correction d0 (uniform change of curvature)
    s0, _ = _score(m, cs, ys[near], Z[near], xb[near][None, :] + GRID[:, None] * Z[near][None, :] ** 2 / 2)
    S = 100.0 * s0.mean(1) - W_DK * np.abs(GRID) * 500.0
    if k_ins is not None:
        S = S - 0.5 * W_DK * np.abs(kprof[0] + GRID - k_ins) * 500.0
    d0 = float(GRID[int(np.argmax(S))])
    if not first:
        lim = RATE * max(ds, 0.1)
        d0 = float(np.clip(d0, -lim, lim))
    xb = xb + d0 * Z ** 2 / 2
    # 2. far correction d1 beyond a break, only with clear support
    best = None
    spread = np.zeros((2, len(_zg)))
    i0 = int(np.argmin(np.abs(GRID)))
    cands = []
    for zb in BREAKS:
        far = Z >= zb
        if far.sum() < 12:
            continue
        ramp = np.maximum(0.0, Z[far] - zb) ** 2 / 2
        s1, _ = _score(m, cs, ys[far], Z[far], xb[far][None, :] + GRID[:, None] * ramp[None, :])
        S1 = 100.0 * s1.mean(1) - W_DK * np.abs(GRID) * 500.0
        j = int(np.argmax(S1))
        g = (S1[j] - S1[i0]) * far.sum()
        cands.append((zb, S1, j))
        if S1[j] - S1[i0] >= GAIN and (best is None or g > best[0]):
            best = (g, zb, float(GRID[j]))
    d1, zb1 = (best[2], best[1]) if best else (0.0, None)
    k_new = kprof + d0
    if d1:
        k_new = k_new + np.where(_zg >= zb1, d1, 0.0)
        xb = xb + d1 * np.maximum(0.0, Z - zb1) ** 2 / 2
    # 3. how far off could the far part still be
    for zb, S1, j in cands:
        c = j if (d1 and zb == zb1) else i0
        lo, hi = _plausible(S1, c, PLAUS)
        r = np.maximum(0.0, _zg - zb) ** 2 / 2
        spread[0] = np.maximum(spread[0], (GRID[c] - GRID[lo]) * r); spread[1] = np.maximum(spread[1], (GRID[hi] - GRID[c]) * r)
    sig = np.minimum(np.maximum(spread[0], spread[1]), double_integral(cap))
    # 4. enter the map
    _, cov = _score(m, cs, ys, Z, xb[None, :])
    cov = cov[0]
    seen_to = float(Z[cov > 0.5].max()) if (cov > 0.5).any() else 0.0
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
    ax.judged = (ax.Z <= Z_CAP) & (np.arange(H) > v_h + 10) & (ax.half >= 0.25 * P.RAIL_BAND_W)
    top = np.nonzero(ax.judged)[0]
    ax.z_judge = float(ax.Z[top.min()]) if len(top) else 0.0
    ax.d0, ax.d1, ax.zb1, ax.seen_to = d0, d1, zb1, seen_to
    ax.path, ax.odo = path, odo
    return ax


def lat_of(ax, z):
    return float(np.interp(z, _zg, ax.path))


EDGE_M = 0.10            # the outer 10 cm of the band are not judged (edge of the mask jitters)


# ---- blobs (part B) ----
LAT = np.arange(-0.85, 0.8501, 0.05)     # m across the track
MIN_W_M, MIN_ROWS = 0.10, 3              # a missing piece is at least this wide (m across) and this many image rows high
LEG_GAP_M = 1.0                          # two feet at the same distance that together are narrower than this are one object
GAP_ROWS = 2                             # seen rows allowed inside one blob
ENDS_SHARE = 0.85                        # the whole band is missing (share of the judged width)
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


class _Lab:
    __slots__ = ('rows', 'id')

    def __init__(self, i):
        self.id = i; self.rows = {}       # image row -> (first, last) position across


def _same_object(a, b, Z):
    """two pieces that meet further up: legs of one body (same foot distance, narrow together), or a crumb of the mask"""
    fa, fb = max(a.rows), max(b.rows)
    if min(len(a.rows), len(b.rows)) < MIN_ROWS:
        return True
    za, zb = Z[fa], Z[fb]
    near = max(za, zb) - min(za, zb) <= max(2.0, 0.08 * max(za, zb), 8.0 * max(za, zb) ** 2 / P.F_TIMES_H)
    r = min(fa, fb)
    xa, xb = a.rows.get(r) or a.rows[min(a.rows, key=lambda q: abs(q - r))], b.rows.get(r) or b.rows[min(b.rows, key=lambda q: abs(q - r))]
    span = (max(xa[1], xb[1]) - min(xa[0], xb[0]) + 1) * 0.05 * min(za, zb) / Z[r]
    return near and span <= LEG_GAP_M


def label_regions(miss, Z):
    """Connected missing pieces, grown from the train outwards. Pieces with separate feet that only meet further up (behind a body) stay separate."""
    H = miss.shape[0]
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
                    if _same_object(g, a, Z):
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


def missing_blobs(rail_prob, ax, tm=None, labels=None, thing_lut=None):
    """One dict per separate missing piece of expected rail:
       z_foot, z_end (m), lat (m, middle at the foot), w_m (width of the object), h_m (height; a lower bound if open_top), area_m2 (silhouette inside the band),
       share (part of the judged band that is missing), depth (how clearly the network says 'not rail'), kind: 'blob' | 'mask ends' | 'behind nearer body'."""
    q = rectify(rail_prob, ax)
    Z, H = ax.Z, ax.H
    valid = np.isfinite(q)
    miss = valid & (np.nan_to_num(q, nan=1.0) < 0.5)
    nval = valid.sum(1)
    seen_share = np.where(nval > 0, (valid & ~miss).sum(1) / np.maximum(nval, 1), np.nan)
    s = np.nonzero(np.nan_to_num(seen_share) >= 0.5)[0]
    reach = float(Z[s.min()]) if len(s) else 0.0                 # furthest place where half of the band is seen
    usual = float(np.median(tm.reach[-30:])) if (tm is not None and len(tm.reach) >= 5) else None
    out = []
    for a in label_regions(miss, Z):
        rr = np.array(sorted(a.rows)); x0 = np.array([a.rows[r][0] for r in rr]); x1 = np.array([a.rows[r][1] for r in rr])
        b, t = int(rr.max()), int(rr.min())
        zf = P.F_FOOT / (b + 0.5 - ax.v_h); zb = float(Z[b])
        sc = zb / Z[rr]                                          # metres at the object per metre at the ground row
        w = (x1 - x0 + 1) * 0.05 * sc
        area = float((w * zb / P.F_PX).sum())
        foot = rr >= b - max(2, int(0.25 * (b - t + 1)))
        share = float(np.mean((x1 - x0 + 1)[foot] / np.maximum(nval[rr][foot], 1)))
        full = float(np.mean((x1 - x0 + 1) / np.maximum(nval[rr], 1)))
        open_top = t <= int(np.nonzero(ax.judged)[0].min()) + 2 or float(Z[t]) >= reach
        depth = float(np.mean([1.0 - np.nanmean(q[r, i:j + 1]) for r, i, j in zip(rr, x0, x1)]))
        c = dict(r0=t, r1=b, rows=len(rr), z_foot=float(zf), z_end=float(Z[t]), lat=float(np.mean(LAT[x0[foot]] + LAT[x1[foot]]) / 2 * 1.0),
                 lat0=float(LAT[x0[foot]].min()), lat1=float(LAT[x1[foot]].max()), w_m=float(np.percentile(w, 90)), h_m=float(P.CAM_H * (1 - zb / Z[t])),
                 area_m2=area, share=share, full=full, depth=depth, open_top=bool(open_top), foot_cut=bool(b >= H - 2), sig=float(ax.sig[b]), kind='blob', body=None, reg=a.rows)
        # the mask simply ends: nothing seen further out over the whole width, about where it usually ends
        if open_top and full >= ENDS_SHARE and zb >= 0.97 * reach and (usual is None or zb >= (1 - END_TOL) * usual):
            c['kind'] = 'mask ends'
        if labels is not None:
            c.update(_body(c, ax, labels, thing_lut, rr, x0, x1))
        out.append(c)
    if tm is not None:
        tm.reach.append(reach); del tm.reach[:-60]
    return out, dict(reach=reach, usual=usual, q=q)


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
