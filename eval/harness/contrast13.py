"""Step 13, direction B: expected background at a radar echo's place, contrast against it, accumulation, segmentation. Class-agnostic:
"something stands on the track here, and this is its shape"; nothing in this file knows what a person is.
Input per picture: the picture and the echo list (id, range z, pixels per metre s, foot row v, track-centre column u) that variants/bg13.py
dumps from the system's radar rows, or that external13.py simulates from labels. No mask of this picture is needed.

Metric crop  every echo is resampled to the SAME metric grid: G px per metre, lateral -XW..+XW m around the track centre, height Y0..Y1 m
             above the foot (far echoes are enlarged: 4.6 x at 900 m). In these coordinates a thing standing at the echo's range has its
             true size and the horizon lies CAM_H above the foot whatever the range.
Stabilise    Shake: the picture's far part is registered to the previous picture (phase correlation around the vanishing point) and the
             shifts are summed. Echo.step takes the echo's place minus that sum, uses its running median over the last pictures (the far
             track centre the system gives wanders by 1-3 m between pictures) and adds the sum back.
Register     each crop is then shifted onto the echo's running mean crop (normalised correlation of gradient images, +-SH m, sub-pixel).
             "temporal" = the registered mean of the last N_ACC crops: shake out, range change in the scale. A static thing is in it too.
Expected     what should be at a pixel if nothing narrow stood there: its row continues sideways. For three metric scales D the mean of the
             pixels D m to the left and D m to the right (a lateral top-hat sized by the radar range; rail lines, ballast and whatever
             lies behind continue across a thing narrower than D). Per channel (L, a, b of Lab = lightness and the two colour-opponent
             axes, and the gradient magnitude of L) the residual is |observed - expected|, for the scale with the smallest colour distance.
             (First round, dropped: one 2.2 m hole filled by row interpolation, Telea inpainting and the track's cross profile continued
             along rays to the vanishing point. The far track centre is not known to 1 m, and a hole that wide is not predicted in clutter.)
Contrast     z per channel = (residual - median) / (1.4826 MAD) over the CONTROL stretches of the same picture (the same rows beside the
             search zone: the local background variability), negative values cut, the four channels added in quadrature / 2.
             Accumulated: the registered residual maps averaged over the last N_ACC pictures, then the same z against the equally averaged
             controls.
Object score peak of the z map smoothed over BOX_W x BOX_H m inside the search zone (|x| <= HX, foot band); the same peak inside each
             control zone is the false statistic of the same picture.
Segment      pixels of the zone with z >= Z_SEG, connected; a piece counts as STANDING when its lowest row lies within FOOT_TOL m of the
             radar's foot row and its height is H_MIN..H_MAX m (a mast or a trunk runs through the band and is refused; a mark on the
             ground is lower than H_MIN). The piece with the largest summed z is the echo's thing. GrabCut (cheap control) and SAM (prompt:
             the contrast peak + the piece's box, sam13.py) refine it. Output: mask, height and width in metres from the radar range.
The code is causal: every echo keeps only its own past. Never reads evaluate.py."""
import collections, json, os, sys

import cv2
import numpy as np

G = 24.0; XW = 8.0; Y0, Y1 = -1.5, 4.0; CAM_H = 2.271
HX = 3.5; DS = (0.45, 0.7, 1.0); W_AB = 2.0; SH = 0.8; PULL = 0.0; LEASH = (2.0, 1.2); N_ACC = int(os.environ.get('B13_NACC', '15')); N_POS = 25
BOX_W, BOX_H = 0.3, 0.6; Z_SEG = float(os.environ.get('B13_ZSEG', '3.0')); FOOT_TOL = 1.0; H_MIN, H_MAX = 0.3, 2.5; ZONE_Y = (-FOOT_TOL, H_MAX + 0.3)
W, H = int(2 * XW * G), int((Y1 - Y0) * G)
xs = (np.arange(W) + 0.5) / G - XW; ys = Y1 - (np.arange(H) + 0.5) / G                     # metres of every column / row
col = lambda x: int(round((x + XW) * G)); row = lambda y: int(round((Y1 - y) * G))
MARG = max(DS) + 0.1; EXTRA = None
ZONES = {'c': (-HX, HX), 'l': (-XW + MARG, -HX - 0.2), 'r': (HX + 0.2, XW - MARG)}


def zone_mask(a, b):
    m = np.zeros((H, W), bool); m[row(ZONE_Y[1]):row(ZONE_Y[0]), col(a):col(b)] = True; return m


HM = {k: zone_mask(*z) for k, z in ZONES.items()}; CTL = HM['l'] | HM['r']


class Stabiliser:
    """summed picture shift of the far scene (phase correlation of a window around the vanishing point with the previous picture)"""
    def __init__(self, u_vp=670.3, v_h=355.3, w=320, h=96):
        self.box = (int(u_vp - w / 2), int(v_h - 0.7 * h), w, h); self.prev = None; self.s = np.zeros(2); self.win = cv2.createHanningWindow((w, h), cv2.CV_32F)

    def step(self, img):
        x, y, w, h = self.box; g = cv2.cvtColor(img[y:y + h, x:x + w], cv2.COLOR_BGR2GRAY).astype(np.float32)
        if self.prev is not None:
            (dx, dy), r = cv2.phaseCorrelate(self.prev, g, self.win)
            if r > 0.05 and abs(dx) < 25 and abs(dy) < 25: self.s += (dx, dy)
        self.prev = g; return self.s.copy()


def metric_crop(img, u, v, s, dx=0.0, dy=0.0):
    """the echo's surroundings on the metric grid; (dx, dy) = registration shift in metric pixels"""
    k = s / G; M = np.float32([[k, 0, u - XW * s + dx * k], [0, k, v - Y1 * s + dy * k]])
    return cv2.warpAffine(img, M, (W, H), flags=cv2.WARP_INVERSE_MAP | (cv2.INTER_CUBIC if k < 1 else cv2.INTER_AREA), borderMode=cv2.BORDER_REPLICATE)


def grad(g):
    g = cv2.GaussianBlur(g, (0, 0), 1.5); return cv2.magnitude(cv2.Sobel(g, cv2.CV_32F, 1, 0), cv2.Sobel(g, cv2.CV_32F, 0, 1))


def shift_to(tmpl, cur, s, lim=SH):
    """shift (metric px) that puts `cur` onto `tmpl`: correlation of gradient images, searched +-lim m (at most +-4 picture px: the stabiliser took the rest)"""
    m = max(2, int(min(lim * G, 4 * G / s))); a = grad(tmpl); b = grad(cur); t = a[m:H - m, m:W - m]
    r = cv2.matchTemplate(b, t, cv2.TM_CCOEFF_NORMED); _, mx, _, (px, py) = cv2.minMaxLoc(r)
    def sub(i, n, f):
        if 0 < i < n - 1:
            a_, b_, c_ = f(i - 1), f(i), f(i + 1); d = a_ - 2 * b_ + c_
            return i + (0.5 * (a_ - c_) / d if abs(d) > 1e-9 else 0.0)
        return float(i)
    return sub(px, r.shape[1], lambda i: r[py, i]) - m, sub(py, r.shape[0], lambda i: r[i, px]) - m, float(mx)


def expect(lab):
    """the lateral top-hat expectations -> [(H, W, 3)] one per scale"""
    out = []
    for d in DS:
        k = int(round(d * G)); e = np.empty_like(lab); e[:, k:-k] = 0.5 * (lab[:, 2 * k:] + lab[:, :-2 * k]); e[:, :k] = lab[:, :k]; e[:, -k:] = lab[:, -k:]; out.append(cv2.blur(e, (max(1, k // 3) | 1, 1)))
    return out


def residual(lab):
    """-> (4, H, W) residuals of L, a, b and gradient magnitude against the expectation whose colour distance is smallest at the pixel; and that expectation"""
    wv = np.float32([1.0, W_AB, W_AB]); E = expect(lab); D = np.stack([np.sqrt((((lab - e) * wv) ** 2).sum(2)) for e in E]); k = D.argmin(0); e = np.choose(k[..., None], E)
    gm = grad(lab[..., 0]); ge = np.min([np.abs(gm - grad(x[..., 0])) for x in E], 0)
    return np.concatenate([np.abs(lab - e).transpose(2, 0, 1), ge[None]]).astype(np.float32), e


def zmap(R):
    out = np.zeros((H, W), np.float32)
    for r in R:
        c = r[CTL]; med = np.median(c); mad = 1.4826 * np.median(np.abs(c - med)) + 1e-3; out += np.clip((r - med) / mad, 0, None) ** 2
    return np.sqrt(out) / 2


def peak(z, key):
    """largest box-smoothed z inside a zone, and where (metres)"""
    b = cv2.blur(z, (max(1, int(BOX_W * G)), max(1, int(BOX_H * G)))); b = np.where(HM[key], b, -1.0); r, c = np.unravel_index(int(np.argmax(b)), b.shape)
    return float(b[r, c]), float(xs[c]), float(ys[r])


def pieces(z, key='c', z_seg=None):
    """standing pieces of a zone, best first -> [dict(mask, h, w, x, y0, sum, area)]"""
    z_seg = Z_SEG if z_seg is None else z_seg; zb = cv2.GaussianBlur(z, (0, 0), 1.0)
    m = ((zb >= z_seg) & HM[key]).astype(np.uint8); m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8)); n, L, st, cen = cv2.connectedComponentsWithStats(m, connectivity=8); out = []
    for i in range(1, n):
        x, y, w, h, a = st[i]; yb = ys[min(H - 1, y + h - 1)] - 0.5 / G; hm = h / G
        if abs(yb) > FOOT_TOL or not H_MIN <= hm <= H_MAX or yb + hm > H_MAX + 0.2 or a < 0.03 * G * G: continue
        out.append(dict(mask=L == i, h=hm, w=w / G, x=float(xs[int(cen[i][0])]), y0=float(yb), sum=float(zb[L == i].sum()) / G / G, area=a / G / G, box=[int(x), int(y), int(x + w), int(y + h)], zmax=float(zb[L == i].max())))
    return sorted(out, key=lambda p: -p['sum'])


def grabcut(bgr, piece, pad=0.5):
    """GrabCut on the metric crop around the piece: the piece = probable thing (its core certain), a margin of `pad` m = probable background, the rest background"""
    yy, xx = np.nonzero(piece); p = int(pad * G); y0, y1, x0, x1 = max(0, yy.min() - p), min(H, yy.max() + p + 1), max(0, xx.min() - p), min(W, xx.max() + p + 1)
    m = np.full((H, W), cv2.GC_BGD, np.uint8); m[y0:y1, x0:x1] = cv2.GC_PR_BGD; m[piece] = cv2.GC_PR_FGD; core = cv2.erode(piece.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0; m[core] = cv2.GC_FGD
    try: cv2.grabCut(bgr, m, None, np.zeros((1, 65), np.float64), np.zeros((1, 65), np.float64), 3, cv2.GC_INIT_WITH_MASK)
    except cv2.error: return piece
    out = (m == cv2.GC_FGD) | (m == cv2.GC_PR_FGD); return out if out.any() else piece


def shape(mask):
    """height, width (m), lateral centre and foot height of a mask on the metric grid"""
    yy, xx = np.nonzero(mask); return dict(h=(yy.max() - yy.min() + 1) / G, w=(xx.max() - xx.min() + 1) / G, x=float(xs[int(np.median(xx))]), y0=float(ys[yy.max()] - 0.5 / G), area=float(mask.sum()) / G / G)


class Echo:
    """one radar echo over time: a tracker in picture coordinates (the place of the metric crop's origin point = foot at the track centre)"""
    def __init__(self):
        self.t = None; self.n = 0; self.crops = collections.deque(maxlen=N_ACC); self.R = collections.deque(maxlen=N_ACC); self.pos = collections.deque(maxlen=N_POS); self.p = None; self.stab = None; self.s = None

    def step(self, img, u, v, s, stab=(0.0, 0.0)):
        """u, v, s: where the system puts the echo in this picture; stab: the stabiliser's summed shift"""
        stab = np.asarray(stab, float); self.pos.append((u - stab[0], v - stab[1])); med = np.median(np.array(self.pos), 0) + stab
        if self.p is None: self.p = med.copy()
        else:
            self.p = self.p + (stab - self.stab); self.p[1] += CAM_H * 0 + (v - self.v_sys) * 0                                # carried with the scene
            self.p += PULL * (med - self.p)                                                                                    # slow pull to the system's place: no drift
        self.stab = stab; self.v_sys = v; g0 = cv2.cvtColor(metric_crop(img, self.p[0], self.p[1], s), cv2.COLOR_BGR2GRAY).astype(np.float32); q = 1.0
        if self.t is not None:
            dx, dy, q = shift_to(self.t, g0, s)
            if q >= 0.3: self.p += np.array([dx, dy]) * s / G
        self.p = np.clip(self.p, med - np.array(LEASH) * s, med + np.array(LEASH) * s)                                           # never farther than LEASH m from the system's place
        c = metric_crop(img, self.p[0], self.p[1], s); g = cv2.cvtColor(c, cv2.COLOR_BGR2GRAY).astype(np.float32)
        self.t = g if self.t is None else 0.85 * self.t + 0.15 * g; self.n += 1; self.crops.append(c.astype(np.float32))
        lab = cv2.cvtColor(c, cv2.COLOR_BGR2LAB).astype(np.float32); R, e = residual(lab)
        if EXTRA is not None: R = np.concatenate([R, EXTRA(c)[None].astype(np.float32)])                # e.g. the DINOv2 patch-feature residual of cls13.py
        self.R.append(R); k = s / G
        place = (float(self.p[0] - XW * s), float(self.p[1] - Y1 * s), float(k))                    # picture pixel of metric pixel (X, Y): place[0] + X k, place[1] + Y k
        return dict(crop=c, mean=np.mean(self.crops, 0).astype(np.uint8), exp=cv2.cvtColor(np.clip(e, 0, 255).astype(np.uint8), cv2.COLOR_LAB2BGR), z1=zmap(R), za=zmap(np.mean(self.R, 0)), shift=(float(self.p[0] - med[0]), float(self.p[1] - med[1]), q), n=len(self.R), place=place)


def heat(z, top=8.0):
    return cv2.applyColorMap(np.clip(z / top * 255, 0, 255).astype(np.uint8), cv2.COLORMAP_INFERNO)
