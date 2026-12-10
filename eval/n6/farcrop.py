"""The far crop of one frame (N7): x4 (96 px field, v25) or x8 (48 px field), each 384 x 384 for the network, plain or with a contrast stretch fitted on this crop only.
Variants: x4 x8 plain, +p percentile stretch, +c CLAHE. Everything here is causal: one crop in, one crop out."""
import cv2
import numpy as np
FOOT = {4: (48, 70), 8: (24, 35)}; OUT = 384
shift = lambda x, y: np.array([[1, 0, x], [0, 1, y], [0, 0, 1]], float)


def enlarge(img, T, sc):
    """T: image px -> 96 px crop geometry (foot at (48, 70)). Float BGR, 384 x 384; the foot lands on FOOT[sc] * sc."""
    fx, fy = FOOT[sc]; U = np.array([[sc, 0, (sc - 1) / 2], [0, sc, (sc - 1) / 2], [0, 0, 1]], float) @ shift(fx - 48, fy - 70) @ T
    return cv2.warpAffine(img.astype(np.float32), U[:2], (OUT, OUT), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)


def sky_mask(Y):
    """bright region that touches the top edge (Otsu on this crop); empty if the crop has no clearly brighter top"""
    y8 = np.clip(Y, 0, 255).astype(np.uint8); t, m = cv2.threshold(y8, 0, 1, cv2.THRESH_BINARY + cv2.THRESH_OTSU); no = np.zeros(Y.shape, bool)
    if m.all() or not m.any() or Y[m > 0].mean() - Y[m == 0].mean() < 40:
        return no
    _, lab = cv2.connectedComponents(m); top = np.unique(lab[0][m[0] > 0]); s = np.isin(lab, top[top > 0]) if len(top) else no
    return s if s.mean() < 0.9 else no


def contrast(x, mode, gmax=4.0):
    """stretch of the region below the skyline. p: its 1st-99th percentile to 16-240 (never compresses, gain <= 4). c: CLAHE (4 x 4 tiles, clip 3) on its brightness, the sky untouched."""
    if not mode:
        return x
    Y = x @ np.array([.114, .587, .299], np.float32); sky = sky_mask(Y); v = Y[~sky]; lo, hi = np.percentile(v, [1, 99])
    if mode == 'p':
        g = min(gmax, 224 / max(hi - lo, 1)); return x if g <= 1 else (x - lo) * g + 16
    y = np.clip((np.minimum(Y, hi) - lo) / max(hi - lo, 1), 0, 1) * (hi - lo) + lo; z = cv2.createCLAHE(3.0, (4, 4)).apply((y * 256).astype(np.uint16)).astype(np.float32) / 256
    r = np.clip((z + 1) / (Y + 1), 0.25, gmax); r = np.where(sky, 1.0, r).astype(np.float32); return x * cv2.GaussianBlur(r, (0, 0), 2)[..., None]


def crop(img, T, variant):
    sc = int(variant[1]); return np.clip(contrast(enlarge(img, T, sc), variant[2:]) + .5, 0, 255).astype(np.uint8)


def canvas(m, variant):
    """96 x 96 network map -> person probability per source px, foot at (48, 70), zero outside the x8 field"""
    if variant[1] == '4':
        return m
    c = np.zeros((96, 96), np.float32); c[35:83, 24:72] = m.reshape(48, 2, 48, 2).mean((1, 3)); return c
