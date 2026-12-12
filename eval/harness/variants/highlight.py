"""Step 8: the crop CLIP gets, with the highlight directed by the rail mask (variants/region.py), and the image-encoder interface.
    render(img, box, region, band, style) -> (crop 224 x 224 BGR, alpha 224 x 224 in 0..1)
  box      (x0, y0, side) in frame pixels; ctx_box() widens today's crop about its centre (2x, 3x), band_box() is the narrow veto crop
  region   (x0, y0, x1, y1) frame pixels (region.py), or None (then nothing is drawn: the crop stays plain)
  band     (rows, lo, hi) of region.band_rows, or None
  style    plain   nothing drawn
           ell     thin red ellipse AROUND the region: it circumscribes the region's rectangle with 15 % room, at least MIN_AX crop pixels,
                   2 px line, so the line never lies on the thing
           dim     everything outside (our band + the region) blurred and darkened; inside sharp, soft edge
           blur    the same, blurred only (FGVP)
           matt    not a drawing: plain crop, and the class token of CLIP's last block attends only to the patches of the region
                   (or of band + region): clip_full() below, 'masked class-token attention'
           both    dim, then ell
           long    long_view(): as wide as today's crop, 2 or 3 times as long along the track, letterboxed (not squashed); rect = the same
                   with the track straightened; tiles(): overlapping squares along the track instead
           alpha   plain crop; the alpha channel (the region, soft) is what a mask-input model takes (Alpha-CLIP style)
  Colours are BGR here (OpenCV); the encoders flip to RGB, so (0, 0, 255) is red for CLIP.
Encoders: get_encoder(name, namer) -> object with .encode(crops, alphas=None) -> unit vectors, .T text matrix, .names, .uses_alpha.
  'clip' = today's CLIP (naming.Namer). A mask-input model is added by registering a class in ENCODERS; styles with alpha are skipped by
  calib8_set.py for encoders whose uses_alpha is False."""
import cv2
import numpy as np

MIN_AX, RED, DIM, BLUR = 9, (0, 0, 255), 0.55, 4.0


def ctx_box(box, c):
    x0, y0, sd = box; return (x0 - (c - 1) * sd / 2, y0 - (c - 1) * sd / 2, c * sd)


def band_box(u, v, s, w=1.70):
    sd = max(24.0, 1.3 * w * s); return (u - sd / 2, v - 0.8 * sd, sd)


def cut(img, box, res=None):
    """the box resampled to 224 px. res = pixel side the content is first brought to (a reference of another distance shown as sharp as
    the thing's own crop: 'same pixel size')"""
    x0, y0, sd = box
    if res is not None and abs(res - sd) > 1:
        n = int(max(8, round(res))); k = n / sd; M = np.float32([[k, 0, -x0 * k], [0, k, -y0 * k]])
        small = cv2.warpAffine(img, M, (n, n), flags=cv2.INTER_AREA if k < 1 else cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
        return cv2.resize(small, (224, 224), interpolation=cv2.INTER_CUBIC)
    k = 224 / sd; M = np.float32([[k, 0, -x0 * k], [0, k, -y0 * k]])
    return cv2.warpAffine(img, M, (224, 224), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)


def long_view(img, box, c, band, region, rect=False, grey=114):
    """a crop as wide as `box` and c times as long along the track (up and down the picture about the box's centre), letterboxed into the
    square with grey bars, never squashed. rect: every row is shifted so that our band's centre runs straight up the middle (the track's
    curve is followed). -> (crop 224, virtual box, region, band): the last three are what draw() / fg_region() need for this crop."""
    x0, y0, sd = box; L = c * sd; yt = y0 - (c - 1) * sd / 2; k = 224.0 / L; w = int(round(sd * k)); pad = (224 - w) // 2
    ii, jj = np.mgrid[0:224, 0:w].astype(np.float32); ys = yt + ii / k; sh = np.zeros_like(ys); mid = y0 + sd / 2
    cen = None
    if rect and band is not None:
        by, lo, hi = band; ok = np.isfinite(lo) & np.isfinite(hi)
        if ok.sum() >= 6:                                        # a smooth centre line (cubic through the band's rows): single rows of a switch do not tear the picture
            A = np.polyfit(by[ok] - mid, 0.5 * (lo[ok] + hi[ok]), 3); y_lo, y_hi = by[ok].min(), by[ok].max(); cen = lambda y: np.polyval(A, np.clip(y, y_lo, y_hi) - mid); sh = (cen(ys) - cen(mid)).astype(np.float32)
    tall = cv2.remap(img, (x0 + jj / k + sh).astype(np.float32), ys.astype(np.float32), cv2.INTER_LINEAR if k < 1 else cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    out = np.full((224, 224, 3), grey, np.uint8); out[:, pad:pad + w] = tall; vb = (x0 - pad / k, yt, L)
    if cen is not None:
        if region is not None: d = float(cen(0.5 * (region[1] + region[3])) - cen(mid)); region = (region[0] - d, region[1], region[2] - d, region[3])
        d = cen(by) - cen(mid); band = (by, lo - d, hi - d)
    if band is not None:                                         # the bars are not band
        by, lo, hi = band; band = (by, np.clip(lo, x0, x0 + sd), np.clip(hi, x0, x0 + sd))
    return out, vb, region, band


def tiles(box, band, n=3):
    """n overlapping square boxes along the track: the thing's own box, one half a side nearer and one half a side farther, each centred on our band"""
    x0, y0, sd = box; out = [box]; cen = None
    if band is not None:
        by, lo, hi = band; ok = np.isfinite(lo) & np.isfinite(hi)
        if ok.sum() >= 2: cen = lambda y: float(np.interp(y, by[ok], 0.5 * (lo[ok] + hi[ok])))
    for d in ([0.5, -0.5] if n == 3 else [0.5]):
        yc = y0 + sd / 2 + d * sd; dx = (cen(yc) - cen(y0 + sd / 2)) if cen else 0.0; out.append((x0 + dx, y0 + d * sd, sd))
    return out


def ellipse_of(box, region):
    """centre and half-axes in crop pixels"""
    x0, y0, sd = box; k = 224 / sd; a, b, c, d = region
    cx, cy = ((a + c) / 2 - x0) * k, ((b + d) / 2 - y0) * k
    ax, ay = max(MIN_AX, 1.15 * 0.7071 * (c - a) * k + 2), max(MIN_AX, 1.15 * 0.7071 * (d - b) * k + 2)
    return (int(round(cx)), int(round(cy))), (int(round(ax)), int(round(ay)))


def keep_mask(box, region, band):
    """1 inside our band or the region, 0 outside (crop pixels, soft edge)"""
    x0, y0, sd = box; k = 224 / sd; m = np.zeros((224, 224), np.float32)
    if band is not None:
        ys, lo, hi = band; ok = np.isfinite(lo) & np.isfinite(hi)
        if ok.sum() >= 2:
            L = np.stack([(lo[ok] - x0) * k, (ys[ok] - y0) * k], 1); R = np.stack([(hi[ok] - x0) * k, (ys[ok] - y0) * k], 1)
            cv2.fillPoly(m, [np.round(np.concatenate([L, R[::-1]])).astype(np.int32)], 1.0)
    if region is not None:
        a, b, c, d = region; cv2.rectangle(m, (int(np.floor((a - x0) * k)) - 2, int(np.floor((b - y0) * k)) - 2), (int(np.ceil((c - x0) * k)) + 2, int(np.ceil((d - y0) * k)) + 2), 1.0, -1)
    return cv2.GaussianBlur(m, (0, 0), 2.0)


def alpha_of(box, region):
    x0, y0, sd = box; k = 224 / sd; m = np.zeros((224, 224), np.float32)
    if region is None: return np.ones((224, 224), np.float32)
    a, b, c, d = region; cv2.rectangle(m, (int(round((a - x0) * k)), int(round((b - y0) * k))), (int(round((c - x0) * k)), int(round((d - y0) * k))), 1.0, -1)
    return m


def draw(c, box, region, band, style):
    """the highlight on an already cut 224 px crop c of `box`"""
    al = alpha_of(box, region)
    if style in ('plain', 'alpha') or region is None: return c, al
    out = c
    if style in ('dim', 'both', 'blur'):
        m = keep_mask(box, region, band)[..., None]; out = (c * m + (1.0 if style == 'blur' else DIM) * cv2.GaussianBlur(c, (0, 0), BLUR) * (1 - m)).astype(np.uint8)
    if style in ('ell', 'both'):
        out = out.copy(); ce, axes = ellipse_of(box, region); cv2.ellipse(out, ce, axes, 0, 0, 360, RED, 2, cv2.LINE_AA)
    return out, al


def render(img, box, region, band, style):
    return draw(cut(img, box), box, region, band, style)


def patch_mask(m, how='max'):
    """224 x 224 mask -> 14 x 14 patch mask (bool): any pixel of the patch ('max') or at least 30 % of it ('mean')"""
    q = m.reshape(14, 16, 14, 16); return (q.max((1, 3)) > 0.5) if how == 'max' else (q.mean((1, 3)) >= 0.3)


def fg_region(box, region, grow=0.15):
    """patches of the region, widened by 15 % and never empty"""
    if region is None: return np.ones((14, 14), bool)
    a, b, c, d = region; g = grow * max(c - a, d - b); m = patch_mask(alpha_of(box, (a - g, b - g, c + g, d + g)))
    if not m.any():
        x0, y0, sd = box; i, j = int(np.clip(((b + d) / 2 - y0) / sd * 14, 0, 13)), int(np.clip(((a + c) / 2 - x0) / sd * 14, 0, 13)); m[i, j] = True
    return m


def fg_band(box, region, band):
    return patch_mask(keep_mask(box, None, band), 'mean') | fg_region(box, region)


def clip_full(namer, crops, fgs=(), patches=False):
    """one pass of the namer's CLIP over 224 px BGR crops -> (E plain, [E with the class token's last-block attention restricted to fg], P)
    fgs = list of (n, 14, 14) bool arrays; P = unit patch tokens (n, 196, 768) of the last block if patches. No new weights."""
    t = namer.t; m = namer.m; vm = m.vision_model; F = t.nn.functional
    with t.no_grad():
        x = t.from_numpy(np.ascontiguousarray(np.stack(crops)[..., ::-1])).to(namer.dev).permute(0, 3, 1, 2).float() / 255.0          # BGR -> RGB
        mu, sd = (t.tensor(v, device=namer.dev).view(1, 3, 1, 1) for v in (namer.proc.image_processor.image_mean, namer.proc.image_processor.image_std))
        x = (x - mu) / sd; x = x.half() if next(m.parameters()).dtype == t.float16 else x
        hs = vm(pixel_values=x, output_hidden_states=True).hidden_states; h = hs[-2]; last = vm.encoder.layers[-1]
        proj = lambda z: F.normalize(m.visual_projection(vm.post_layernorm(z)).float(), dim=-1).cpu().numpy()
        E = proj(hs[-1][:, 0]); out = []
        for fg in fgs:
            a = t.zeros((len(crops), 1, 197, 197), device=namer.dev, dtype=h.dtype); bgm = ~t.from_numpy(np.asarray(fg).reshape(len(crops), 196)).to(namer.dev)
            a[:, 0, 0, 1:] = bgm.to(h.dtype) * t.finfo(h.dtype).min
            try: o = last(h, attention_mask=a)
            except TypeError: o = last(h, a, None)
            o = o[0] if isinstance(o, (tuple, list)) else o; out.append(proj(o[:, 0]))
        P = F.normalize(hs[-1][:, 1:].float(), dim=-1).cpu().numpy().astype(np.float16) if patches else None
    return E, out, P


class ClipEncoder:
    uses_alpha = False

    def __init__(self, namer): self.n = namer; self.T, self.names = namer.T, namer.names
    def encode(self, crops, alphas=None): return self.n.encode(crops)


ENCODERS = {'clip': ClipEncoder}


def get_encoder(name, namer=None):
    return ENCODERS[name](namer)
