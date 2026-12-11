"""N20: one training patch = 96 x 96 source px at the target scale, the pointed-at place at (48, 70) (the geometry of v25's far crop).
Person-equivalent height hp = height of 1.7 m in px. Annotations: rows (x_foot, y_foot, h, w, flag) in patch px, flag 1 = standing person, 2 = ignore region, 3 = other object."""
import cv2
import numpy as np
S, FOOT, K = 112, np.array([48.0, 70.0]), 12
SETTINGS = dict(feather=0.5, opacity=0.95, s0=0.6, sr=0.8, motion=0.0, noise=1.0, match=0.5, shadow=0.15, contrast=1.0, sharpen=0.0)


def region(img, foot, r, rng):
    """area-averaged S x S cut of img around foot, r native px per target px, random sub-pixel phase. -> low (float), A = native px -> low px"""
    n = max(8, int(round(S * r))); r = n / S; c = np.array([56.0, 78.0]) + rng.uniform(-.5, .5, 2); o = np.asarray(foot, float) + .5 - c * r          # native corner of the region
    x0, y0 = np.floor(o).astype(int); fx, fy = o - [x0, y0]; H, W = img.shape[:2]; X = np.clip(np.arange(x0, x0 + n + 1), 0, W - 1); Y = np.clip(np.arange(y0, y0 + n + 1), 0, H - 1)
    p = img[Y[0]:Y[-1] + 1, X[0]:X[-1] + 1]; l, t = int(np.searchsorted(X, X[0], 'right')) - 1, int(np.searchsorted(Y, Y[0], 'right')) - 1
    p = cv2.copyMakeBorder(p, t, n + 1 - t - p.shape[0], l, n + 1 - l - p.shape[1], cv2.BORDER_REFLECT_101 if min(p.shape[:2]) > max(t, l, n + 1 - t - p.shape[0], n + 1 - l - p.shape[1], 1) else cv2.BORDER_REPLICATE)
    p = cv2.warpAffine(p, np.float64([[1, 0, -fx], [0, 1, -fy]]), (n, n), flags=cv2.INTER_LINEAR if r > 2 else cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    return cv2.resize(p, (S, S), interpolation=cv2.INTER_AREA).astype(np.float32), np.array([[1 / r, 0, (.5 - o[0]) / r - .5], [0, 1 / r, (.5 - o[1]) / r - .5]])


def move(A, boxes):
    """native boxes (x0, y0, x1, y1, flag) -> rows (x_foot, y_foot, h, w, flag) in low px"""
    return [((A[0, 0] * (b[0] + b[2]) / 2 + A[0, 2]), A[1, 1] * b[3] + A[1, 2], A[1, 1] * (b[3] - b[1]), A[0, 0] * (b[2] - b[0]), b[4]) for b in boxes]


def degrade(x, rng):
    """blur to the sharpness N12 measured (edges 1.0-1.1 px), sometimes the camera's own sharpening, haze / low contrast, colour cast, noise, JPEG"""
    s = rng.uniform(.3, .8); x = cv2.GaussianBlur(x, (0, 0), s)
    if rng.uniform() < .35:
        x = x + rng.uniform(.2, .9) * (x - cv2.GaussianBlur(x, (0, 0), 1.0))
    if rng.uniform() < .4:
        c = rng.uniform(.35, 1); m = x.reshape(-1, 3).mean(0); x = m + c * (x - m) + rng.uniform(-25, 35)
    if rng.uniform() < .5:
        x = x * rng.uniform(.9, 1.1, 3).astype(np.float32)
    if rng.uniform() < .3:
        x = 255 * np.power(np.clip(x, 0, 255) / 255, rng.uniform(.6, 1.6))
    n = rng.uniform(.5, 3.0); x = x + rng.normal(0, n, x.shape[:2] + (1,)) + rng.normal(0, .5 * n, x.shape)
    return cv2.imdecode(cv2.imencode('.jpg', np.clip(x, 0, 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, int(rng.uniform(70, 98))])[1], 1)


def paste(x, cut, foot, h, rng, settings=SETTINGS):
    """cut-out (colour, mask) of any kind onto the low image; the same call for persons, objects and empty (texture) pastes"""
    import paste_real as PR
    q = dict(settings, opacity=rng.uniform(.85, 1), s0=rng.uniform(.2, .45), sr=rng.uniform(.05, .3), match=rng.uniform(0, .4), shadow=rng.uniform(0, .3), feather=rng.uniform(.1, .4), contrast=rng.uniform(.8, 1.15))
    y = np.clip(x, 0, 255).astype(np.uint8); col, m = cut
    if rng.uniform() < .5:
        col, m = col[:, ::-1].copy(), m[:, ::-1].copy()
    return y.astype(np.float32) if not PR.paste_real(y, (col, m), foot[0], foot[1], h, q, rng) else y.astype(np.float32)


def finish(x, rows, rng):
    """degrade, cut the 96 px patch with the place at (48, 70)"""
    p = degrade(x, rng)[8:104, 8:104]; R = np.zeros((K, 5), np.float32); rows = [(a - 8, b - 8, h, w, f) for a, b, h, w, f in rows]
    rows = [r for r in rows if r[0] + r[3] > -10 and r[0] - r[3] < 106 and r[1] > -5 and r[1] - r[2] < 100]; rows.sort(key=lambda r: abs(r[0] - 48) + abs(r[1] - 70))
    for i, r in enumerate(rows[:K]):
        R[i] = r
    return p, R


def offs(hp, rng, sd=.5):
    """where the pointed-at place lies relative to the true foot, native-free units of target px: covers v25's search gate"""
    return np.array([rng.uniform(-1, 1) * .95 * hp, rng.uniform(-1, 1) * min(11, 1.0 * hp)]) if rng.uniform() < sd else np.array([rng.normal(0, 1), rng.normal(0, 2)])


def blob(tex, rng):
    """an 'empty paste': a person-like or random upright shape filled with texture from another picture"""
    h = int(rng.uniform(40, 90)); w = int(h * rng.uniform(.18, .6)); m = np.zeros((h, w), np.uint8)
    for _ in range(int(rng.randint(1, 5))):
        a, b = int(w * rng.uniform(.15, .5)), int(h * rng.uniform(.12, .5)); cv2.ellipse(m, (int(w * rng.uniform(.3, .7)), int(rng.uniform(b, max(b + 1, h - b)))), (max(1, a), max(1, b)), rng.uniform(-20, 20), 0, 360, 1, -1)
    if rng.uniform() < .5:
        cv2.rectangle(m, (int(w * .3), int(h * .2)), (int(w * .7), h - 1), 1, -1)
    ys, xs = np.nonzero(m); m = m[ys.min():ys.max() + 1, xs.min():xs.max() + 1]; y, x = rng.randint(0, tex.shape[0] - m.shape[0]), rng.randint(0, tex.shape[1] - m.shape[1])
    return tex[y:y + m.shape[0], x:x + m.shape[1]].copy(), m.copy()
