"""Fast version of core.align + core.score (same idea, same thresholds), written to run in a few ms per frame pair.
What is saved: only the track strip is kept per frame (three resolutions); each distance band works at the resolution where one pixel is about 3-4 cm;
the bed is lined up on that small picture; all seven patches of a place are cut from ONE straightened patch (2.2 m wide), shifts are index shifts
instead of new samplings, and sums over the patches come from running sums. The nearer bands are only used when the direct line-up fails."""
import numpy as np, cv2
import core as C
cv2.setNumThreads(1)
LEV = (2, 1, 0)                         # resolution step per band (near -> far), line-up
SLEV = (2, 1, 0)                        # the same for scoring (one step finer was tried: no better)
import os
DX, DY = (float(q) for q in os.environ.get('N24_GRID', '.05,.03').split(','))       # patch grid, m
NC, NR = round(2.2 / DX), round(.45 / DY)
SHIFT = [(1, 1), (0, 1), (2, 1), (1, 0), (1, 2)] if os.environ.get("N24_CROSS", "0") == "1" else [(y, x) for y in (0, 1, 2) for x in (0, 1, 2)]
SL = [(round((o - w / 2 + 1.1) / DX), round((o + w / 2 + 1.1) / DX)) for w, h, o, _, _ in C.SHAPES[:7]]
A0 = np.array([a for a, _ in SL]); A1 = np.array([b for _, b in SL]); NS = (A1 - A0) * NR
CX = (np.arange(-1, NC + 1) + .5) * DX - 1.1; CY = (np.arange(-1, NR + 1) + .5) * DY        # with one step of margin for the shifts


class Strip:
    """track strip of one frame in three resolutions; x0, y0 = corner in full-resolution pixels (multiples of 4)"""
    def __init__(s, im, view, zmin, zmax):
        h, w = im.shape[:2]; z = np.array([zmin, zmin * 1.5, zmin * 3, zmax]); c = view['line'](z); e = 1.7 * view['f'] / z + 26
        s.x0 = int(max(0, (c - e).min())) // 4 * 4; x1 = int(min(w, (c + e).max())); s.y0 = int(max(0, view['vh'] + view['F'] / zmax - 26)) // 4 * 4; g = im[s.y0:, s.x0:x1]
        if g.ndim == 3: g = cv2.cvtColor(g, cv2.COLOR_BGR2GRAY)
        g = cv2.GaussianBlur(g, (3, 3), .6).astype(np.float32); s.L = [g]; s.shape = (h, w)
        for _ in range(2): s.L.append(cv2.pyrDown(s.L[-1]))


def _to(l, x0, y0):
    """full-resolution pixel -> pixel of level l in a crop starting at (x0, y0)"""
    q = 2. ** l; return np.array([[1 / q, 0, -x0 / q], [0, 1 / q, -y0 / q], [0, 0, 1]])


def align(n, o, H, view, z0, z1, l, search, thr=.45):
    """as core.align, at level l. n, o: Strip of the newer and the older frame"""
    q = 2 ** l; img = n.L[l]; h, w = img.shape; vt = int(max(0, (view['vh'] + view['F'] / z1 - 2 - n.y0) / q)); vb = int(min(h, (view['vh'] + view['F'] / z0 + 2 - n.y0) / q))
    if vb - vt < 12: return H, dict(ok=False, g=0.)
    zs = np.geomspace(z0, z1, 12); v = (view['vh'] + view['F'] / zs - n.y0) / q - vt; c = (view['line'](zs) - n.x0) / q; e = 1.6 * view['f'] / zs / q
    ul = int(max(0, (c - e).min() - 1)); ur = int(min(w, (c + e).max() + 1)); m = np.zeros((vb - vt, ur - ul), np.uint8); cv2.fillPoly(m, [np.int32(np.r_[np.c_[c - e - ul, v], np.c_[c + e - ul, v][::-1]])], 1)
    s = max(2., C.hpS(view, z0, z1) / q); k = int(2 * s) | 1; hp = lambda a: a - cv2.blur(cv2.blur(a, (k, k)), (k, k)); A = hp(img[vt:vb, ul:ur])
    sy, sx = int(np.ceil(search[0] / q)), int(np.ceil(search[1] / q)); P = max(sy, sx) + 1; B = np.array([[1, 0, ul - P], [0, 1, vt - P], [0, 0, 1.]]); Tn, To = _to(l, n.x0, n.y0), _to(l, o.x0, o.y0)
    Hl = To @ H @ np.linalg.inv(Tn); W = hp(cv2.warpPerspective(o.L[l], Hl @ B, (ur - ul + 2 * P, vb - vt + 2 * P), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE))
    R = cv2.matchTemplate(W[P - sy:W.shape[0] - P + sy, P - sx:W.shape[1] - P + sx], A, cv2.TM_CCORR_NORMED, mask=m.astype(np.float32)); R = np.nan_to_num(R, nan=-1, posinf=-1, neginf=-1); iy, ix = np.unravel_index(int(np.argmax(R)), R.shape)
    M = np.array([[1, 0, ix - sx + P], [0, 1, iy - sy + P]], np.float32); mm = m; ok = True; g = 0.
    for r in range(2):
        try: _, M = cv2.findTransformECC(A, W, M, cv2.MOTION_AFFINE, (3, 12, 5e-4), cv2.warpAffine(mm, M, (W.shape[1], W.shape[0]), flags=cv2.INTER_NEAREST), 3)
        except cv2.error: ok = False; break
        E = C.local_ncc(A, cv2.warpAffine(W, M, (A.shape[1], A.shape[0]), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE), view, vt)
        if r == 0: m2 = m * (E >= .1); mm = m2 if m2.sum() > .5 * m.sum() else m
    if ok: g = float(np.median(E[m > 0]))
    L = abs(M[0, 0] - 1) + abs(M[1, 1] - 1) + abs(M[1, 0]); D = np.array([[1, 0, ul], [0, 1, vt], [0, 0, 1.]])
    return np.linalg.inv(To) @ Hl @ B @ np.vstack([M, [0, 0, 1]]) @ np.linalg.inv(D) @ Tn, dict(ok=bool(ok and g >= thr and L < .5), g=g, L=float(L))


def lineup(n, o, H, view, bands, b, search):
    a0, a1 = bands[b]; H1, q = align(n, o, H, view, a0 * .9, a1 * 1.15, LEV[b], search)
    if q['ok'] or b == 0: return H1, q
    for i in range(b + 1):                                       # only when the direct try fails: from the near bed outwards
        H2, q = align(n, o, H, view, bands[i][0] * .9, bands[i][1] * 1.15, LEV[i], search)
        if q['ok']: H = H2
    return H2, q


def _samp(s, l, u, v):
    q = 2. ** l; a = u.shape; return cv2.remap(s.L[l], ((u - s.x0) / q).reshape(-1, a[-1]).astype(np.float32), ((v - s.y0) / q).reshape(-1, a[-1]).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE).reshape(a)


def newpatch(n, view, z, l):
    """straightened patches of the newer frame: done once per frame and band, used for every older frame"""
    f = view['f'] / z; c = view['line'](z); foot = view['vh'] + view['F'] / z; u = c[:, None, None] + CX[None, None] * f[:, None, None] * np.ones((1, NR + 2, 1)); v = (foot[:, None] - CY[None] * f[:, None])[..., None] * np.ones((1, 1, NC + 2))
    p = _samp(n, l, u[:, 1:-1, 1:-1], v[:, 1:-1, 1:-1]); cs = lambda a: np.concatenate([np.zeros((len(z), 1), a.dtype), np.cumsum(a, 1)], 1); S = lambda a: (lambda q: q[:, A1] - q[:, A0])(cs(a)); ps = S(p.sum(1)); pp = S((p * p).sum(1)) - ps ** 2 / NS
    h, w = n.shape; rng = (foot[:, None] < h - 1) & (c[:, None] + (A0 * DX - 1.1) * f[:, None] > 0) & (c[:, None] + (A1 * DX - 1.1) * f[:, None] < w - 1)
    return dict(u=u, v=v, c=c, foot=foot, f=f, p=p, ps=ps, pn=np.sqrt(np.maximum(pp, 0)), inside=rng, S=S, z=z)


def score(N, o, H, l):
    """same four numbers as core.score for the first seven patches: (patch, number, place)"""
    z = N['z']; e = .3 * N['f']; xl, yl = C.ap(H, N['c'] - e, N['foot']); xr, yr = C.ap(H, N['c'] + e, N['foot']); s = np.hypot(xr - xl, yr - yl) / (2 * e); x0, y0 = C.ap(H, N['c'], N['foot']); S = N['S']; out = []
    gu, gv = C.ap(H, N['u'], N['v']); uu = x0[:, None, None] + (N['u'] - N['c'][:, None, None]) * s[:, None, None]; uv = y0[:, None, None] + (N['v'] - N['foot'][:, None, None]) * s[:, None, None]
    for mu, mv in ((uu, uv), (gu, gv)):
        Q = _samp(o, l, mu, mv); k = np.full((len(z), 7), -1.); er = np.full((len(z), 7), 1e9)
        for dy in (0, 1, 2):
            q = Q[:, dy:dy + NR]; q1 = q.sum(1); q2 = (q * q).sum(1)
            for dx in [x for y, x in SHIFT if y == dy]:
                rs = S(q1[:, dx:dx + NC]); rn = np.sqrt(np.maximum(S(q2[:, dx:dx + NC]) - rs ** 2 / NS, 0)); pr = S(np.einsum('ijk,ijk->ik', N['p'], q[:, :, dx:dx + NC])) - N['ps'] * rs / NS
                k = np.maximum(k, pr / ((N['pn'] + 3) * (rn + 3))); g = np.clip(pr / np.maximum(N['pn'] + 3, 1e-3) / (rn + 3) * N['pn'] / np.maximum(rn, 1e-3), .7, 1.4); er = np.minimum(er, (N['pn'] ** 2 + (g * rn) ** 2 - 2 * g * pr) / NS)
        out += [np.where(N['inside'], k, np.nan).T, np.where(N['inside'], er, np.nan).T]
    return np.stack([out[0], out[2], out[3], out[1]], 1)                      # up, flat, left-over flat, left-over up
