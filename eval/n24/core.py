"""N24 standing or flat: compare a newer frame with older ones, once warped as flat track bed, once as something standing at that place.
A 'view' gives: f, F (= f * camera height), vh (horizon row), line(z) -> column of the track centre. Homographies H map newer -> older pixels."""
import numpy as np, cv2
cv2.setNumThreads(1)
# patch shapes: (width m, height m, lateral offset m, grid columns, grid rows)
SHAPES = [(1.1, .45, 0., 24, 12), (1.7, .45, 0., 24, 10)] + [(.6, .45, o, 16, 12) for o in (-.8, -.4, 0., .4, .8)] + [(.3, .9, o, 8, 20) for o in (-.5, -.25, 0., .25, .5)]
RATIOS = (1.15, 1.3, 1.5)
at = lambda x: np.arctanh(np.clip(x, -.97, .97))


def plane_H(v1, v2, d, x0=0.):
    """newer -> older pixels for flat ground, travel d (m), horizons from the views, no rotation beyond them"""
    F = v1['F']; U1, U2 = v1['U'], v2['U']; h1, h2 = v1['vh'], v2['vh']
    # q = v - h1;  w = F + d q;  u2 = U2 + (u - U1) F / w;  v2 = h2 + q F / w
    A = np.array([[F, 0, -U1 * F], [0, F, -h1 * F], [0, d, F - d * h1]], float)
    T = np.array([[1, 0, U2], [0, 1, h2], [0, 0, 1]], float)
    return T @ A


def ap(H, u, v):
    w = H[2, 0] * u + H[2, 1] * v + H[2, 2]
    return (H[0, 0] * u + H[0, 1] * v + H[0, 2]) / w, (H[1, 0] * u + H[1, 1] * v + H[1, 2]) / w


def ncc(a, b, m):
    a = a[m] - a[m].mean(); b = b[m] - b[m].mean()
    return float((a * b).sum() / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-6))


def hp(a, s):
    a = a.astype(np.float32); return a - cv2.GaussianBlur(a, (0, 0), s)


def band_mask(view, shape, y0, z0, z1, half=1.6):
    """track bed between z0 and z1 (crop rows from y0)"""
    m = np.zeros(shape, np.uint8); zs = np.geomspace(z0, z1, 24); v = view['vh'] + view['F'] / zs - y0; c = view['line'](zs); w = half * view['f'] / zs
    cv2.fillPoly(m, [np.int32(np.r_[np.c_[c - w, v], np.c_[c + w, v][::-1]])], 1); return m > 0


def align(im1, im2, H, view, z0, z1, search=(12, 6), thr=.45, block=True):
    """refine H on the track bed between z0 and z1. Returns H, info(ok, score, moved)."""
    h, w = im1.shape; vt = int(max(0, view['vh'] + view['F'] / z1 - 2)); vb = int(min(h, view['vh'] + view['F'] / z0 + 2))
    if vb - vt < 14: return H, dict(ok=False, why='small', g=0.)
    c = view['line'](np.array([z0, z1])); hw = 1.6 * view['f'] / z0; ul = int(max(0, min(c) - hw - 2)); ur = int(min(w, max(c) + hw + 2))
    T1 = np.array([[1, 0, ul], [0, 1, vt], [0, 0, 1]], float); sz = (ur - ul, vb - vt); s = hpS(view, z0, z1)
    a = cv2.GaussianBlur(im1[vt:vb, ul:ur], (0, 0), .8); A = hp(a, s)
    vz = dict(view); m = band_mask({**view, 'line': lambda z: view['line'](z) - ul}, (vb - vt, ur - ul), vt, z0, z1)
    P = 20
    W = cv2.warpPerspective(im2, np.linalg.inv(H @ np.array([[1, 0, ul - P], [0, 1, vt - P], [0, 0, 1]], float)), (sz[0] + 2 * P, sz[1] + 2 * P), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE); Wh = hp(W, s)
    # coarse shift search in the newer frame's pixels
    R = cv2.matchTemplate(Wh, A, cv2.TM_CCORR_NORMED, mask=m.astype(np.float32)) ; R = np.nan_to_num(R, nan=-1, posinf=-1, neginf=-1)
    yy, xx = np.mgrid[-P:P + 1, -P:P + 1]; R[(abs(yy) > search[0]) | (abs(xx) > search[1])] = -1
    iy, ix = np.unravel_index(np.argmax(R), R.shape); dy, dx = iy - P, ix - P
    # affine refinement, two rounds; the second leaves out blocks that do not fit (objects)
    M = np.array([[1, 0, dx + P], [0, 1, dy + P]], np.float32); mm = m.copy(); ok = True; cc = -1.
    for r in range(2):
        try: cc, M = cv2.findTransformECC(A, Wh, M, cv2.MOTION_AFFINE, (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 15, 3e-4), cv2.warpAffine(mm.astype(np.uint8), M, (Wh.shape[1], Wh.shape[0]), flags=cv2.INTER_NEAREST), 3)
        except cv2.error: ok = False; break
        B = cv2.warpAffine(Wh, M, sz, flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE)
        e = local_ncc(A, B, view, vt); bad = e < .1
        if r == 0: mm = m & ~bad if (m & ~bad).sum() > .5 * m.sum() else m
    g = float(np.median(e[m])) if ok else 0.; M3 = np.vstack([M, [0, 0, 1]])
    H2 = H @ np.array([[1, 0, ul - P], [0, 1, vt - P], [0, 0, 1]], float) @ M3 @ np.linalg.inv(T1)
    L = abs(M[0, 0] - 1) + abs(M[1, 1] - 1) + abs(M[1, 0])
    return H2, dict(ok=bool(ok and g >= thr and L < .5), g=g, cc=float(cc), dy=int(dy), dx=int(dx), L=float(L))


def cascade(im1, im2, H, view, bands, b, search):
    """line up the nearest bed first, then carry the result outwards to band b"""
    for i in range(b + 1):
        a0, a1 = bands[i]; H2, q = align(im1, im2, H, view, a0 * .9, a1 * 1.15, search)
        if q['ok']: H = H2
    return H2, q


def hpS(view, z0, z1): return max(4., .35 * view['f'] / np.sqrt(z0 * z1))


def local_ncc(A, B, view, vt):
    z = np.sqrt(1.); k = max(7, int(A.shape[0] / 8) | 1); b = lambda x: cv2.blur(x, (2 * k + 1, k))
    ma, mb = b(A), b(B); return (b(A * B) - ma * mb) / (np.sqrt(np.maximum(b(A * A) - ma * ma, 1e-2) * np.maximum(b(B * B) - mb * mb, 1e-2)))


def patches(view, z, shp):
    w, h, o, NX, NY = shp; z = z[:, None, None]; gx = (((np.arange(NX) + .5) / NX - .5) * w + o)[None, None]; gy = ((np.arange(NY) + .5) / NY * h)[None, :, None]
    u = view['line'](z) + gx * view['f'] / z * np.ones_like(gy); v = (view['vh'] + view['F'] / z - gy * view['f'] / z) * np.ones_like(gx)
    return u, v


def samp(im, u, v):
    s = u.shape; return cv2.remap(im, u.reshape(s[0], -1).astype(np.float32), v.reshape(s[0], -1).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)


def nz(a): a = a - a.mean(1, keepdims=True); n = np.linalg.norm(a, axis=1, keepdims=True); return a / (n + 3.), n


def pyr(im):
    o = [im.astype(np.float32)]
    for _ in range(3): o.append(cv2.pyrDown(o[-1]))
    return o


def samp_l(P, l, u, v): return samp(P[l], (u + .5) / 2 ** l - .5, (v + .5) / 2 ** l - .5)


def score(P1, P2, H, view, z, shp, sh=1.0):
    """correlation of each place with the older frame under 'flat' and under 'standing here'"""
    u, v = patches(view, z, shp); f = view['f']; w = shp[0]; NX = shp[3]; n = len(z); flat = np.full(n, -1.); up = np.full(n, -1.); ef = np.full(n, 1e9); eu = np.full(n, 1e9); H_, W_ = P1[0].shape
    foot = view['vh'] + view['F'] / z; cu = view['line'](z) + shp[2] * f / z
    inside = (foot < H_ - 1) & (u.min((1, 2)) > 0) & (u.max((1, 2)) < W_ - 1)
    e = .3 * f / z; xl, yl = ap(H, cu - e, foot); xr, yr = ap(H, cu + e, foot); s = np.hypot(xr - xl, yr - yl) / (2 * e); x0, y0 = ap(H, cu, foot)
    gu, gv = ap(H, u, v); uu = x0[:, None, None] + (u - cu[:, None, None]) * s[:, None, None]; uv = y0[:, None, None] + (v - foot[:, None, None]) * s[:, None, None]
    lev = np.clip(np.floor(np.log2(np.maximum(w * f / z / NX, 1.))).astype(int), 0, 3)
    for l in np.unique(lev):
        q = np.where((lev == l) & inside)[0]
        if not len(q): continue
        p, pn = nz(samp_l(P1, l, u[q], v[q])); st = sh * 2 ** l; N = p.shape[1]
        for dy in (-.7, 0, .7):
            for dx in (-1, 0, 1):
                for (mu, mv), c, e in (((gu, gv), flat, ef), ((uu, uv), up, eu)):
                    r, rn = nz(samp_l(P2, l, mu[q] + dx * st, mv[q] + dy * st)); k = (p * r).sum(1); c[q] = np.maximum(c[q], k); g = np.clip(k * pn[:, 0] / np.maximum(rn[:, 0], 1e-3), .7, 1.4)
                    e[q] = np.minimum(e[q], (pn[:, 0] ** 2 + (g * rn[:, 0]) ** 2 - 2 * g * k * (pn[:, 0] + 3) * (rn[:, 0] + 3)) / N)      # grey levels squared left over
    f_ = lambda a: np.where(inside, a, np.nan)
    return f_(up), f_(flat), f_(ef), f_(eu)
