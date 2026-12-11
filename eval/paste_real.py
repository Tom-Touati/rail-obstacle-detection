"""Realistic person paste (pre-registered in eval/out/paste_realism_prereg.md, section 5).

Replaces inject_synth.paste (opaque, hard edge, area resize of non-premultiplied BGRA, one fixed blur, no noise) with a
physically motivated compositor. Pipeline, in order:

  1. cut-out: person mask eroded 1 px; colours outside the mask are re-filled by inpainting (no background halo);
  2. downscale colour and alpha with the area filter (pixel integration) to the target height, feet placed at a
     sub-pixel position (affine resample of the premultiplied pair);
  3. optical blur sigma = sqrt(s0^2 + (sr * 30 / h)^2) px, optional horizontal motion blur of length L px (premultiplied);
  4. alpha feather (extra gaussian on alpha) and opacity cap;
  5. local colour / exposure match: cut-out colours moved toward the mean and std of the ring around the target (strength k);
  6. sensor noise: gaussian noise of g x the host's local noise sigma added inside the paste;
  7. contact shadow: soft dark ellipse on the ground at the feet (strength s);
  8. alpha composite onto the host; the caller writes the host with its own JPEG quantisation tables (write_jpeg_like).

paste_old() is inject_synth.paste (the old method) copied verbatim for the like-for-like comparison.
"""
import io
import numpy as np
import cv2
from PIL import Image, JpegImagePlugin

PERSON_IDS = (19, 20, 21, 22)

DEFAULT = dict(feather=0.5, opacity=0.95, s0=0.6, sr=0.8, motion=0.0, noise=1.0, match=0.5, shadow=0.15, contrast=1.0, sharpen=0.0)


def make_cut(img_bgr, labels, box):
    """Cut-out (colour image, mask) of the person-labelled component inside `box` (largest overlapping component)."""
    x0, y0, x1, y1 = [int(round(v)) for v in box]
    x0, y0 = max(0, x0 - 2), max(0, y0 - 2)
    x1, y1 = min(img_bgr.shape[1], x1 + 2), min(img_bgr.shape[0], y1 + 2)
    m = np.isin(labels[y0:y1, x0:x1], PERSON_IDS).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    n, cc, st, _ = cv2.connectedComponentsWithStats(m, 8)
    if n < 2:
        return None
    k = 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA]))
    m = (cc == k).astype(np.uint8)
    ys, xs = np.nonzero(m)
    sl = (slice(ys.min(), ys.max() + 1), slice(xs.min(), xs.max() + 1))
    return img_bgr[y0:y1, x0:x1][sl].copy(), m[sl].copy()


def to_bgra_old(cut):
    col, m = cut
    alpha = cv2.erode(m * 255, np.ones((3, 3), np.uint8))
    return np.dstack([col, alpha])


def paste_old(img, cut_bgra, u, v, hp):
    """inject_synth.paste (keep_top = 1, lateral 0), copied verbatim. In place; True if anything was pasted."""
    h, w = cut_bgra.shape[:2]
    s = hp / h
    nw, nh = max(1, int(round(w * s))), max(2, int(round(h * s)))
    c = cv2.resize(cut_bgra, (nw, nh), interpolation=cv2.INTER_AREA if s < 1 else cv2.INTER_LINEAR)
    c = cv2.GaussianBlur(c, (0, 0), 0.6)
    x0, y0 = int(round(u - nw / 2)), int(round(v - hp + 1))
    X0, Y0, X1, Y1 = max(0, x0), max(0, y0), min(img.shape[1], x0 + nw), min(img.shape[0], y0 + nh)
    if X1 <= X0 or Y1 <= Y0:
        return False
    sub = c[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0]
    a = sub[:, :, 3:4].astype(np.float32) / 255.0
    img[Y0:Y1, X0:X1] = (a * sub[:, :, :3] + (1 - a) * img[Y0:Y1, X0:X1]).astype(np.uint8)
    return True


def host_noise_sigma(img, x0, y0, x1, y1):
    """Local sensor-noise sigma (grey levels) of the host: robust spread of the high-pass residual in the ring."""
    H, W = img.shape[:2]
    gx, gy = max(8, int(0.5 * (x1 - x0))), max(8, int(0.5 * (y1 - y0)))
    X0, Y0, X1, Y1 = max(0, x0 - gx), max(0, y0 - gy), min(W, x1 + gx), min(H, y1 + gy)
    Y = cv2.cvtColor(img[Y0:Y1, X0:X1], cv2.COLOR_BGR2GRAY).astype(np.float32)
    hp = Y - cv2.GaussianBlur(Y, (0, 0), 1.0)
    return float(1.4826 * np.median(np.abs(hp - np.median(hp))) * 1.3)        # 1.3: the blur removes some noise


def paste_real(img, cut, u, v, hp, p, rng):
    """Composite the cut-out (colour, mask) with its feet at (u, v) (float) and height hp px. In place."""
    col, m = cut
    h0, w0 = m.shape
    # 1. cut-out: eroded mask, background colours re-filled
    me = cv2.erode(m, np.ones((3, 3), np.uint8))
    if me.sum() < 10:
        me = m
    fill = cv2.inpaint(col, (1 - me).astype(np.uint8) * 255, 3, cv2.INPAINT_TELEA)
    # 2. area downscale of colour and alpha (colour is valid everywhere, so no premultiplying needed)
    s = hp / h0
    nw, nh = max(2, int(round(w0 * s))), max(2, int(round(hp)))
    interp = cv2.INTER_AREA if s < 1 else cv2.INTER_CUBIC
    c = cv2.resize(fill, (nw, nh), interpolation=interp).astype(np.float32)
    a = cv2.resize(me.astype(np.float32), (nw, nh), interpolation=interp)
    # sub-pixel placement on a padded canvas (feet at bottom centre of the resized cut-out)
    pad = 6
    cw, ch = nw + 2 * pad, nh + 2 * pad
    ox = u - nw / 2.0 - pad                      # canvas origin (float) in host coordinates
    oy = v + 1.0 - nh - pad
    ix, iy = int(np.floor(ox)), int(np.floor(oy))
    fx, fy = ox - ix, oy - iy                    # shift the content by (fx, fy) inside the integer-aligned canvas
    M = np.float32([[1, 0, fx + pad - pad], [0, 1, fy]])
    canv = np.zeros((ch, cw, 4), np.float32)
    canv[pad:pad + nh, pad:pad + nw, :3] = c * a[:, :, None]                  # premultiplied
    canv[pad:pad + nh, pad:pad + nw, 3] = a
    canv = cv2.warpAffine(canv, M, (cw, ch), flags=cv2.INTER_LINEAR, borderValue=0)
    # 3. optical + motion blur (premultiplied pair)
    sig = float(np.hypot(p['s0'], p['sr'] * 30.0 / max(hp, 4.0)))
    if sig > 0.05:
        canv = cv2.GaussianBlur(canv, (0, 0), sig)
    if p['motion'] > 0.4:
        L = int(round(p['motion'])) | 1
        canv = cv2.filter2D(canv, -1, np.ones((1, L), np.float32) / L)
    X0, Y0, X1, Y1 = max(0, ix), max(0, iy), min(img.shape[1], ix + cw), min(img.shape[0], iy + ch)
    if X1 <= X0 or Y1 <= Y0:
        return False
    sub = canv[Y0 - iy:Y1 - iy, X0 - ix:X1 - ix]
    A = sub[:, :, 3]
    if p['feather'] > 0.05:
        A = cv2.GaussianBlur(A, (0, 0), p['feather'])
    A = np.clip(A, 0, 1)
    C = sub[:, :, :3] / np.maximum(sub[:, :, 3:4], 1e-3)                       # un-premultiply (before the feather)
    C = np.where(sub[:, :, 3:4] > 0.02, C, img[Y0:Y1, X0:X1].astype(np.float32))
    host = img[Y0:Y1, X0:X1].astype(np.float32)
    # 5. local colour / exposure match toward the ring
    bx0, by0, bx1, by1 = int(u - nw / 2), int(v - nh), int(u + nw / 2), int(v)
    gx, gy = max(6, int(0.4 * nw)), max(6, int(0.4 * nh))
    RX0, RY0, RX1, RY1 = max(0, bx0 - gx), max(0, by0 - gy), min(img.shape[1], bx1 + gx), min(img.shape[0], by1 + gy)
    ring = img[RY0:RY1, RX0:RX1].reshape(-1, 3).astype(np.float32)
    k = p['match']
    wsum = float(A.sum())
    if k > 0 and wsum > 3 and len(ring) > 20:
        w = (A / wsum)[:, :, None]
        mc = (C * w).sum((0, 1))
        sc = np.sqrt(((C - mc) ** 2 * w).sum((0, 1))) + 1e-3
        mr, sr_ = ring.mean(0), ring.std(0) + 1e-3
        gain = np.clip(1 - k + k * sr_ / sc, 0.4, 1.4)
        C = (C - mc) * gain + mc + k * (mr - mc)
    if p.get('contrast', 1.0) != 1.0 and wsum > 3:
        w = (A / wsum)[:, :, None]
        mc2 = (C * w).sum((0, 1))
        C = (C - mc2) * p['contrast'] + mc2
    # 6. sensor noise inside the paste
    if p['noise'] > 0:
        sg = host_noise_sigma(img, bx0, by0, bx1, by1) * p['noise']
        C = C + rng.normal(0, 1, C.shape[:2])[:, :, None] * sg * np.array([1.0, 1.0, 1.0], np.float32)
    # 7. contact shadow
    if p['shadow'] > 0:
        yy, xx = np.mgrid[Y0:Y1, X0:X1].astype(np.float32)
        rx, ry = 0.32 * nh * 0.45 + 1.0, max(1.0, 0.045 * nh)
        d = ((xx - u) / rx) ** 2 + ((yy - (v + 0.3 * ry)) / ry) ** 2
        host = host * (1 - p['shadow'] * np.exp(-d))[:, :, None]
    al = (A * p['opacity'])[:, :, None]
    comp = al * C + (1 - al) * host
    if p.get('sharpen', 0.0) > 0:                  # in-camera edge enhancement, local to the paste (amendment A2)
        sh = comp + p['sharpen'] * (comp - cv2.GaussianBlur(comp, (0, 0), 1.0))
        loc = np.clip(cv2.GaussianBlur(A, (0, 0), 1.5) * 1.5, 0, 1)[:, :, None]
        comp = comp + loc * (sh - comp)
    img[Y0:Y1, X0:X1] = np.clip(comp, 0, 255).astype(np.uint8)
    return True


def write_jpeg_like(path, img_bgr, host_path, quality=90):
    """Write img with the JPEG quantisation tables and chroma subsampling of the host file (so the unedited parts
    re-encode as they were); falls back to `quality` if the host has no tables."""
    rgb = Image.fromarray(cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB))
    try:
        h = Image.open(host_path)
        qt = h.quantization
        sub = JpegImagePlugin.get_sampling(h)
        rgb.save(path, 'JPEG', qtables=qt, subsampling=sub if sub >= 0 else '4:2:0')
    except Exception:
        rgb.save(path, 'JPEG', quality=quality)


def jpeg_bytes_like(img_bgr, host_path):
    bio = io.BytesIO()
    rgb = Image.fromarray(cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB))
    h = Image.open(host_path)
    sub = JpegImagePlugin.get_sampling(h)
    rgb.save(bio, 'JPEG', qtables=h.quantization, subsampling=sub if sub >= 0 else '4:2:0')
    return bio.getvalue()
