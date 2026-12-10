"""v26 part 1: the expected rail (track axis fitted from both edges separately), the seen mask inside it, and the missing-rail blobs in rail
coordinates. Pure functions on one segmented frame; no decision is taken here. Geometry only (turnout recognition is not used).

    ax = fit_axis(rail_bool, state)                  # state = AxisState() kept between frames (causal)
    blobs = missing_blobs(rail_bool, ax)

Notation: d = row - v_h, Z = F_TIMES_H / d (range of a ground point), mask width of one track w(d) = RAIL_BAND_W d / CAM_H px.
Centre line u(d) = U_VP + A d / 300 + B + 30 C / d (the perspective form of lateral offset + heading + curvature, as in v23)."""
import numpy as np
import params as P

K_HUBER = 1.5            # Huber knee in units of the robust scale
SCALE_MIN_PX = 1.5       # lower bound of the robust residual scale (mask edge jitter)
N_PRIOR = 20.0           # ridge weight (observations per coefficient) towards the previous frame's coefficients
N_PRIOR_FIRST = 2.0
MIN_OBS = 60             # edge observations needed to update the model
D_MIN = 8                # rows closer to the horizon than this are not used
HOLE_RUN_M = 0.2         # a row is a hole row if the expected band has a not-seen stretch at least this wide (m, and >= 4 px)
MIN_ROWS = 3             # a blob needs this many hole rows
GAP_ROWS = 1             # hole rows closer than this many rows are one blob
MIN_BAND_PX = 6.0        # rows whose expected band is narrower are not judged
REACH_FRAC = 0.5         # reach limit: the top-most row where this share of the band is seen


# switches of the geometry iterations (eval/out/v26_prereg.md part A); all False = the first prototype (I0)
CFG = dict(prior_shift=False,     # F1: carry the previous model forward by the odometer and let a frame move it only by MAX_STEP_M
           gauge_pairs=False,     # F2: rows whose run width is not one gauge band only vote weakly and only if close to the carried line
           curv_limit=False,      # F3: curvature bounded; rows above the last well-seen row are not used (no curved extrapolation)
           )
MAX_STEP_M = 0.10        # F1: largest lateral move of the model per frame at 20 / 50 / 100 m
PAIR_OK = (0.85, 1.15)   # F2: run width / expected width of a trusted pair
PAIR_W_BAD = 0.2         # F2: weight of the edges of a row that is not a trusted pair
EDGE_GATE = 0.35         # F2: such an edge only votes if within this many widths of the carried line
KAPPA_MAX = 1.0 / 300.0  # F3: m^-1
REF_Z = (20.0, 50.0, 100.0)


class AxisState:
    def __init__(self):
        self.theta = None
        self.odo = None

    def copy(self):
        c = AxisState(); c.theta = None if self.theta is None else self.theta.copy(); c.odo = self.odo
        return c


class Axis:
    pass


def _runs_row(r):
    d = np.diff(np.concatenate(([0], r.astype(np.int8), [0])))
    return np.nonzero(d == 1)[0], np.nonzero(d == -1)[0]


def u_of(theta, d):
    d2 = np.maximum(d, 2.0)
    return P.U_VP + theta[0] * d2 / 300.0 + theta[1] + theta[2] * 30.0 / d2


def _shift(theta, delta):
    """Move the line (A, B, C) forward by delta metres: y0' = y0 + th delta + kappa delta^2 / 2, th' = th + kappa delta."""
    f, F = P.F_PX, P.F_TIMES_H
    y0, th, ka = theta[0] * F / (300.0 * f), theta[1] / f, 60.0 * theta[2] / (f * F)
    y0, th = y0 + th * delta + 0.5 * ka * delta ** 2, th + ka * delta
    return np.array([y0 * 300.0 * f / F, th * f, ka * f * F / 60.0])


def lat_at(theta, z):
    d = P.F_TIMES_H / z
    return (u_of(theta, np.array([d]))[0] - P.U_VP - 0.0) * z / P.F_PX


def fit_axis(rail, state, v_h=None, odo=None):
    """Fit the centre line from the left and the right mask edge of the run nearest to the model, each edge a separate robust observation
    (the known width ties them): a row where one edge is hidden or pulled out keeps the other edge's vote."""
    H, W = rail.shape
    v_h = P.V_H if v_h is None else v_h
    d = np.arange(H, dtype=float) - v_h
    wexp = P.RAIL_BAND_W * np.maximum(d, 0.0) / P.CAM_H
    have = state is not None and state.theta is not None
    prior = state.theta if have else np.zeros(3)
    if have and CFG['prior_shift'] and odo is not None and state.odo is not None:
        prior = _shift(prior, max(0.0, odo - state.odo))
    prior0 = prior.copy()
    npw = N_PRIOR if have else N_PRIOR_FIRST
    th = prior.copy()
    good_rows = np.array([0])
    rows = np.arange(int(v_h) + D_MIN, H)
    runs = {v: _runs_row(rail[v]) for v in rows}
    n_used = 0
    for it in range(6):
        u0 = u_of(th, d)
        X, y, rw, rowv = [], [], [], []
        for v in rows:
            s, e = runs[v]
            if len(s) == 0 or wexp[v] < 3:
                continue
            lo, hi = u0[v] - 0.75 * wexp[v], u0[v] + 0.75 * wexp[v]
            ov = np.minimum(e, hi) - np.maximum(s, lo)
            k = int(np.argmax(ov))
            if ov[k] < 0.2 * wexp[v]:
                continue
            dd = d[v]
            f = np.array([dd / 300.0, 1.0, 30.0 / dd])
            yl, yr = s[k] + 0.5 * wexp[v] - P.U_VP, e[k] - 0.5 * wexp[v] - P.U_VP
            wl = wr = 1.0
            if CFG['gauge_pairs'] and have:
                q = (e[k] - s[k]) / wexp[v]
                if not (PAIR_OK[0] <= q <= PAIR_OK[1]):
                    ref = u_of(prior0, np.array([dd]))[0] - P.U_VP
                    wl = PAIR_W_BAD if abs(yl - ref) <= EDGE_GATE * wexp[v] else 0.0
                    wr = PAIR_W_BAD if abs(yr - ref) <= EDGE_GATE * wexp[v] else 0.0
            X.append(f); y.append(yl); rw.append(wl)       # left edge votes for the centre
            X.append(f); y.append(yr); rw.append(wr)       # right edge votes for the centre
            rowv.append(v); rowv.append(v)
        if len(y) < MIN_OBS:
            break
        X, y, rw, rowv = np.array(X), np.array(y), np.array(rw), np.array(rowv)
        r = y - X @ th
        scale = max(SCALE_MIN_PX, 1.4826 * np.median(np.abs(r - np.median(r))))
        w = np.minimum(1.0, K_HUBER * scale / np.maximum(np.abs(r), 1e-9))
        w[np.abs(r) > 4.0 * scale] = 0.0
        w = w * rw
        A = (X * w[:, None]).T @ X + npw * np.eye(3)
        b = (X * w[:, None]).T @ y + npw * prior
        th = np.linalg.solve(A, b)
        n_used = int((w > 0.5).sum())
        good_rows = rowv[w > 0.3 * (rw.max() if rw.max() > 0 else 1.0)]
        if CFG['curv_limit']:
            cmax = P.F_PX * P.F_TIMES_H / 60.0 * KAPPA_MAX
            th[2] = float(np.clip(th[2], -cmax, cmax))
    if have and CFG['prior_shift']:
        dev = max(abs(lat_at(th, z) - lat_at(prior0, z)) for z in REF_Z)
        if dev > MAX_STEP_M:
            th = prior0 + (th - prior0) * (MAX_STEP_M / dev)
    ax = Axis()
    ax.ok = n_used >= MIN_OBS
    ax.last_good = int(good_rows.min()) if (CFG['curv_limit'] and n_used >= MIN_OBS and len(good_rows)) else 0
    ax.n_used = n_used
    if ax.ok and state is not None:
        state.theta = th; state.odo = odo
    ax.theta = th
    ax.v_h = v_h
    ax.d, ax.wexp, ax.uhat = d, wexp, u_of(th, d)
    ax.H, ax.W = H, W
    return ax


def seen_in_band(rail, ax):
    """True rail mask = expected rail AND seen mask (boolean image)."""
    xs = np.arange(ax.W)[None, :]
    half = 0.5 * ax.wexp[:, None]
    band = (np.abs(xs - ax.uhat[:, None]) <= half) & (ax.d[:, None] >= D_MIN)
    return band, band & rail


def missing_blobs(rail, ax):
    """Connected stretches of missing expected rail, in rail coordinates. Returns a list of dicts:
       z_foot (near end, m), z_end (far end of the hidden stretch, m), lat0 / lat1 (m, across, + = right), kind, h_est (m)."""
    band, seen = seen_in_band(rail, ax)
    H = ax.H
    bw = band.sum(1).astype(float)
    sw = seen.sum(1).astype(float)
    judged = bw >= MIN_BAND_PX
    if getattr(ax, 'last_good', 0):
        judged[:ax.last_good] = False
    frac_seen = np.where(judged, sw / np.maximum(bw, 1.0), 0.0)
    top = np.nonzero(frac_seen >= REACH_FRAC)[0]
    reach = int(top.min()) if len(top) else H
    miss_all = band & ~rail
    # longest not-seen stretch per row inside the band
    pad = np.zeros((H, miss_all.shape[1] + 2), np.int8); pad[:, 1:-1] = miss_all
    dd_ = np.diff(pad, axis=1)
    longest = np.zeros(H)
    rs_, cs_ = np.nonzero(dd_ == 1); re_, ce_ = np.nonzero(dd_ == -1)
    np.maximum.at(longest, rs_, (ce_ - cs_).astype(float))
    need = np.maximum(4.0, HOLE_RUN_M * np.maximum(ax.d, 1.0) / P.CAM_H)
    hole = judged & (longest >= need)
    hole[:reach] = False
    rows = np.nonzero(hole)[0]
    out = []
    if len(rows) == 0:
        return out, reach
    groups, a, p = [], rows[0], rows[0]
    for v in rows[1:]:
        if v - p > GAP_ROWS + 1:
            groups.append((a, p)); a = v
        p = v
    groups.append((a, p))
    for a, b in groups:
        if b - a + 1 < MIN_ROWS:
            continue
        miss = band[a:b + 1] & ~seen[a:b + 1]
        rr, cc = np.nonzero(miss)
        if len(rr) == 0:
            continue
        v = a + rr
        lat = (cc - ax.uhat[v]) * P.CAM_H / ax.d[v]
        z_foot = P.F_TIMES_H / (b - ax.v_h) if b < H - 2 else 0.0
        z_end = P.F_TIMES_H / (a - ax.v_h)
        cut = b >= H - 2                                   # the foot is below the image bottom: the stretch is cut, still a blob of a known cause
        full = float((miss.sum(1) / np.maximum(1.0, band[a:b + 1].sum(1))).mean())
        kind = 'mask ends (reach limit)' if (a <= reach + 2 and full > 0.9) else 'blob'
        h_est = float(P.CAM_H * (1.0 - z_foot / z_end)) if (z_foot > 0 and z_end > z_foot) else None
        out.append(dict(r0=int(a), r1=int(b), z_foot=float(z_foot), z_end=float(z_end), lat0=float(np.percentile(lat, 2)), lat1=float(np.percentile(lat, 98)),
                        kind=kind, foot_cut=bool(cut), h_est=h_est, hidden_share=float(len(rr) / max(1, band[a:b + 1].sum()))))
    return out, reach
