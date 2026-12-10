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


class AxisState:
    def __init__(self):
        self.theta = None


class Axis:
    pass


def _runs_row(r):
    d = np.diff(np.concatenate(([0], r.astype(np.int8), [0])))
    return np.nonzero(d == 1)[0], np.nonzero(d == -1)[0]


def u_of(theta, d):
    d2 = np.maximum(d, 2.0)
    return P.U_VP + theta[0] * d2 / 300.0 + theta[1] + theta[2] * 30.0 / d2


def fit_axis(rail, state, v_h=None):
    """Fit the centre line from the left and the right mask edge of the run nearest to the model, each edge a separate robust observation
    (the known width ties them): a row where one edge is hidden or pulled out keeps the other edge's vote."""
    H, W = rail.shape
    v_h = P.V_H if v_h is None else v_h
    d = np.arange(H, dtype=float) - v_h
    wexp = P.RAIL_BAND_W * np.maximum(d, 0.0) / P.CAM_H
    have = state is not None and state.theta is not None
    prior = state.theta if have else np.zeros(3)
    npw = N_PRIOR if have else N_PRIOR_FIRST
    th = prior.copy()
    rows = np.arange(int(v_h) + D_MIN, H)
    runs = {v: _runs_row(rail[v]) for v in rows}
    n_used = 0
    for it in range(6):
        u0 = u_of(th, d)
        X, y = [], []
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
            X.append(f); y.append(s[k] + 0.5 * wexp[v] - P.U_VP)       # left edge votes for the centre
            X.append(f); y.append(e[k] - 0.5 * wexp[v] - P.U_VP)       # right edge votes for the centre
        if len(y) < MIN_OBS:
            break
        X, y = np.array(X), np.array(y)
        r = y - X @ th
        scale = max(SCALE_MIN_PX, 1.4826 * np.median(np.abs(r - np.median(r))))
        w = np.minimum(1.0, K_HUBER * scale / np.maximum(np.abs(r), 1e-9))
        w[np.abs(r) > 4.0 * scale] = 0.0
        A = (X * w[:, None]).T @ X + npw * np.eye(3)
        b = (X * w[:, None]).T @ y + npw * prior
        th = np.linalg.solve(A, b)
        n_used = int((w > 0.5).sum())
    ax = Axis()
    ax.ok = n_used >= MIN_OBS
    ax.n_used = n_used
    if ax.ok and state is not None:
        state.theta = th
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
        kind = 'hidden by something nearer' if b >= H - 2 else ('mask ends (reach limit)' if a <= reach + 2 else 'blob')
        h_est = float(P.CAM_H * (1.0 - z_foot / z_end)) if (z_foot > 0 and z_end > z_foot) else None
        out.append(dict(r0=int(a), r1=int(b), z_foot=float(z_foot), z_end=float(z_end), lat0=float(np.percentile(lat, 2)), lat1=float(np.percentile(lat, 98)),
                        kind=kind, h_est=h_est, hidden_share=float(len(rr) / max(1, band[a:b + 1].sum()))))
    return out, reach
