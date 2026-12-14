"""v25: image-based alignment of past frames (camera rotation between two frames, from distant structure).

Model for a static point seen at q in an earlier frame j and at p in the current frame t (field of view 16 deg, so a small
camera rotation is a shift plus a roll to better than 0.1 px):
    q' = c + R(phi) (q - c) + delta                      rotation j -> t removed
    p  = e + s (q' - e),   s = D_j / D_t >= 1            forward motion: expansion about the direction of travel e
delta, phi come from the image: the part of the flow ACROSS the expansion direction does not depend on the unknown depth D, so
every tracked static point gives one equation (robust least squares, RANSAC start). The scale of the plane that matters
(range Z of the queried object) is exact from the odometer: s = (Z + d) / Z.
"""
import math
import cv2
import numpy as np
import params as P

ROW_MAX = 80             # features down to this many rows under the horizon (ground beyond about 130 m): near ballast aliases
LK = dict(winSize=(21, 21), maxLevel=3, criteria=(cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 30, 0.01))
FB_MAX_PX = 0.5          # forward-backward tracking check
MIN_PTS = 25


def detect(gray, v_h=None, n_max=600):
    """Corners spread over the image above ROW_MAX rows under the horizon."""
    v1 = int((P.V_H if v_h is None else v_h) + ROW_MAX)
    m = np.zeros_like(gray); m[8:v1, 8:-8] = 255
    p = cv2.goodFeaturesToTrack(gray, n_max, 0.005, 9, mask=m, blockSize=5)
    return np.zeros((0, 2), np.float32) if p is None else p.reshape(-1, 2)


def track(g_t, g_j, pts):
    """Current-frame points -> their position in the past frame (with a forward-backward check)."""
    if len(pts) == 0:
        return pts, pts
    a = pts.reshape(-1, 1, 2).astype(np.float32)
    b, s1, _ = cv2.calcOpticalFlowPyrLK(g_t, g_j, a, None, **LK)
    c, s2, _ = cv2.calcOpticalFlowPyrLK(g_j, g_t, b, None, **LK)
    ok = (s1.ravel() == 1) & (s2.ravel() == 1) & (np.linalg.norm((c - a).reshape(-1, 2), axis=1) < FB_MAX_PX)
    return a.reshape(-1, 2)[ok], b.reshape(-1, 2)[ok]


def foe(dpsi=0.0):
    """Direction of travel in the current image: rail vanishing point, moved by half the heading change on a curve."""
    return np.array([P.U_VP - P.F_PX * 0.5 * dpsi, P.V_H])


def _system(p, q, e):
    r = p - e
    L = np.linalg.norm(r, axis=1)
    n = np.stack([-r[:, 1], r[:, 0]], 1) / np.maximum(L, 1e-6)[:, None]           # unit vector across the expansion
    qc = q - e
    # q' - e = qc + phi * perp(qc) + delta ; n . (q' - e) = 0
    A = np.stack([n[:, 0], n[:, 1], (n[:, 0] * -qc[:, 1] + n[:, 1] * qc[:, 0])], 1)
    b = -(n * qc).sum(1)
    return A, b, L


def rotation(p, q, e, rng=None, thr=0.6, iters=200):
    """(delta x, delta y, phi) that maps q (past) to q' (current orientation); (sol, rms inlier residual, inlier mask) or None."""
    if len(p) < MIN_PTS:
        return None
    rng = rng or np.random.RandomState(0)
    A, b, L = _system(p, q, e)
    use = L > 15
    A[:, 2] /= 500.0                                                            # conditioning: phi in 1/500 rad
    ix = np.where(use)[0]
    if len(ix) < MIN_PTS:
        return None
    best = None
    for _ in range(iters):
        k = rng.choice(ix, 3, replace=False)
        try:
            x = np.linalg.solve(A[k], b[k])
        except np.linalg.LinAlgError:
            continue
        if abs(x[0]) > 40 or abs(x[1]) > 40 or abs(x[2] / 500.0) > 0.03:
            continue
        inl = (np.abs(A @ x - b) < thr) & use
        if best is None or inl.sum() > best.sum():
            best = inl
    if best is None or best.sum() < MIN_PTS // 2:
        return None
    for _ in range(3):
        x, *_ = np.linalg.lstsq(A[best], b[best], rcond=None)
        r = np.abs(A @ x - b)
        best = (r < max(0.25, min(thr, 3 * 1.4826 * np.median(r[best])))) & use
        if best.sum() < MIN_PTS // 2:
            return None
    res = float(np.sqrt(np.mean((A[best] @ x - b[best]) ** 2)))
    return np.array([x[0], x[1], x[2] / 500.0]), res, best


def plane_matrix(sol, s, e):
    """2x3 matrix past pixel -> current pixel for the plane at the object's range (s = Z_j / Z)."""
    dx, dy, ph = sol
    R = np.array([[1.0, -ph], [ph, 1.0]])
    M = np.zeros((2, 3))
    M[:, :2] = s * R
    M[:, 2] = e + s * (np.array([dx, dy]) - R @ e)
    return M


def invert(M):
    return cv2.invertAffineTransform(M)


def compose(outer, inner):
    """Rotation j -> t from inner (j -> k) and outer (k -> t), as (dx, dy, phi) about the pixel origin-free form of _system
    (q' = e + R (q - e) + delta with the same e for both; the few-px move of e on a curve is negligible for a roll < 0.5 deg)."""
    dx, dy, ph = outer
    ix, iy, ip = inner
    return np.array([dx + ix - ph * iy, dy + iy + ph * ix, ph + ip])
