"""Step 12: enhancement of the far crop BEFORE the segmenter's second look (and before CLIP): does denoising / super-resolution / contrast
let the zoomed crop name far persons earlier?  Pretrained networks only (sr12_models.py), nothing is trained or fitted on the ride.

The second look (solution_v26/crop25.py) cuts 96 x 96 source pixels around the foot point of a radar echo and enlarges them 4 x with bilinear
interpolation. Here the same 384 x 384 crop is produced by another METHOD from the same pixels (and, for the multi-frame methods, from the
same place in the earlier pictures). Everything is causal: only the current and earlier pictures.

  bilinear                  the crop as it is today (control; byte-identical)
  bicubic, lanczos          other interpolation (controls)
  clahe, usm, gamma         contrast on the bilinear crop: CLAHE on L (clip 2, 4 x 4 tiles), unsharp mask (sigma 1 source px, amount 1), gamma 0.6
  resrgan, swinir           single-image SR x4 on the 128 x 128 source patch (16 px of context each side): Real-ESRGAN x4plus, SwinIR-M real-SR x4 GAN
  rbvsr5, bvsrpp5           video SR x4 over the last 5 pictures (1 s): RealBasicVSR, BasicVSR++ (REDS4); the output for the newest picture is used
  mf_mean5, mf_med9         classical multi-frame: each earlier picture is scaled to the current range (Z_then / Z_now), registered to the current
                            patch (phase correlation, then ECC, translation, sub-pixel) and resampled straight onto the 4 x grid (bicubic);
                            mean of 5 / median of 9 (robust)
  mf_mean5_usm              mf_mean5 + unsharp mask (shift-and-add, then sharpening)
  drizzle9                  drizzle-style accumulation on the 4 x grid: every source pixel of 9 registered pictures is dropped as a shrunken square
                            (pixfrac 0.5); grid cells nobody hit are filled from mf_med9
  <m>_x6, <m>_x8            a LARGER enlargement instead of a sharper one: the 64 x 64 (48 x 48) source pixels around the foot point enlarged 6 x (8 x)
                            for echoes beyond 400 m, bilinear, after m = bilinear / tden5 / nlm5; the network's map is put back on the 96 x 96 grid
  tden5                     temporal denoising only: registered mean of 5 at SOURCE resolution, then the usual bilinear enlargement
  nlm5                      non-local means over 5 registered patches at source resolution (OpenCV fastNlMeansDenoisingColoredMulti; the
                            VBM4D-style stand-in), then bilinear
Use: Enhancer(method).crop(hist) with hist = [(image, (u, v) foot point, Z), ...] oldest first, newest last.  install(V, method) puts it in
front of the far crop's network in a harness variant (variants/v29_s12*.py)."""
import collections, os, time

import cv2
import numpy as np

N, SC, FX, FY = 96, 4, 48, 70                      # as solution_v26/crop25.py
PAD = 16; L = N + 2 * PAD; C0 = np.array([PAD + FX, PAD + FY], float)
METHODS = ['bilinear', 'bicubic', 'lanczos', 'clahe', 'usm', 'gamma', 'resrgan', 'swinir', 'rbvsr5', 'bvsrpp5', 'mf_mean5', 'mf_med9', 'mf_mean5_usm', 'drizzle9', 'tden5', 'nlm5',
           'bilinear_x6', 'bilinear_x8', 'tden5_x6', 'tden5_x8', 'nlm5_x6', 'nlm5_x8']
ZOOM_MIN_Z = 400.0                                 # the larger enlargements show fewer source pixels: only where a person is at most 20 px tall
DEEP = dict(resrgan='resrgan', swinir='swinir', rbvsr5='rbvsr', bvsrpp5='bvsrpp')
A = lambda a, bx, by: np.array([[a, 0, bx], [0, a, by]], float)
warp = lambda img, M, n, flag: cv2.warpAffine(img, M, (n, n), flags=flag, borderMode=cv2.BORDER_REPLICATE)
base_M = lambda f: A(SC, SC * (FX - f[0]) + (SC - 1) / 2, SC * (FY - f[1]) + (SC - 1) / 2)
_hann = cv2.createHanningWindow((L, L), cv2.CV_32F)
_nets = {}


def window(z):
    """the source window (x0, y0, side, in the 96 x 96 crop's pixels) that an enlargement z > 4 shows in 384 px: the foot point stays inside, most of it above"""
    w = N * SC // z; return FX - w // 2, min(N - w, FY - int(0.75 * w)), w


def zoom_M(f, z):
    x0, y0, w = window(z); return A(z, z * (FX - f[0] - x0) + (z - 1) / 2, z * (FY - f[1] - y0) + (z - 1) / 2)


def usm(x, sigma=4.0, amount=1.0):
    b = cv2.GaussianBlur(x, (0, 0), sigma); return cv2.addWeighted(x, 1 + amount, b, -amount, 0)


def clahe(x):
    lab = cv2.cvtColor(x, cv2.COLOR_BGR2LAB); lab[..., 0] = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(4, 4)).apply(lab[..., 0]); return cv2.cvtColor(lab, cv2.COLOR_LAB2BGR)


def gamma(x, g=0.6):
    return (255.0 * (np.arange(256) / 255.0) ** g).astype(np.uint8)[x]


def lr_patch(image, f):
    """128 x 128 source pixels, untouched (whole-pixel origin); e = the sub-pixel rest, so that source = origin + q and the foot is at q = C0 + e"""
    o = np.asarray(f, float) - C0; oi = np.round(o); return warp(image, A(1, -oi[0], -oi[1]), L, cv2.INTER_NEAREST), o - oi, oi


def from_sr(S, e):
    """4 x enlarged 128-patch (512) -> the 384 crop with the foot at (FX, FY) exactly as crop25 places it"""
    return warp(S, A(1, -SC * (PAD + e[0]), -SC * (PAD + e[1])), N * SC, cv2.INTER_LINEAR)


def gray(image, f, r):
    """128 x 128 grey patch around foot f, enlarged by r (earlier pictures: r = Z_then / Z_now), foot at C0"""
    g = image if image.ndim == 2 else cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    return warp(g, A(r, C0[0] - r * f[0], C0[1] - r * f[1]), L, cv2.INTER_LINEAR).astype(np.float32)


def register(cur, past, lim=14.0):
    """d with cur(x) ~ past(x + d), in patch pixels; None when no trustworthy shift is found"""
    (dx, dy), _ = cv2.phaseCorrelate(cur, past, _hann); best = None
    for d in ((dx, dy), (-dx, -dy), (0.0, 0.0)):                                  # the sign convention is settled by the residual, not by the manual
        al = warp(past, A(1, -d[0], -d[1]), L, cv2.INTER_LINEAR); err = float(np.mean(np.abs(al - cur)[12:-12, 12:-12]))
        if best is None or err < best[0]: best = (err, np.array(d, float), al)
    err, d, al = best
    try:
        Wm = np.eye(2, 3, dtype=np.float32); _, Wm = cv2.findTransformECC(cur, al, Wm, cv2.MOTION_TRANSLATION, (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 50, 1e-5), None, 3)
        t = Wm[:, 2].astype(float)
        if np.abs(t).max() < 3.0:
            al2 = warp(past, A(1, -(d[0] + t[0]), -(d[1] + t[1])), L, cv2.INTER_LINEAR); e2 = float(np.mean(np.abs(al2 - cur)[12:-12, 12:-12]))
            if e2 <= err: d, err = d + t, e2
    except cv2.error: pass
    return (d, err) if np.abs(d).max() <= lim else None


class Enhancer:
    def __init__(self, method, dev=None):
        assert method in METHODS, method
        self.method = method; self.base = method.split('_x')[0]; self.ms = []; self.reg = {}; self.dev = dev
        if method in DEEP:
            import torch, sr12_models
            self.t = torch; self.dev = dev or ('cuda' if torch.cuda.is_available() else 'cpu'); k = DEEP[method]
            if k not in _nets: _nets[k] = sr12_models.load(k, self.dev)
            self.net = _nets[k]

    # ---- registered earlier pictures
    def aligned(self, hist, k):
        """[(image, r, d)] newest first, the current picture included (r = 1, d = 0); d: cur(x) ~ past patch(x + d)"""
        img0, f0, Z0 = hist[-1]; g0 = gray(img0, f0, 1.0); out = [(img0, np.asarray(f0, float), 1.0, np.zeros(2))]
        for img, f, Z in list(hist[-k:-1])[::-1]:
            r = float(Z) / float(Z0) if Z and Z0 else 1.0; x = register(g0, gray(img, f, r))
            if x is not None: out.append((img, np.asarray(f, float), r, x[0]))
        return out

    @staticmethod
    def fine_M(f, r, d):                                   # source of an earlier picture -> the 384 grid of the current crop
        return A(SC * r, -SC * r * f[0] - SC * (d[0] - FX) + (SC - 1) / 2, -SC * r * f[1] - SC * (d[1] - FY) + (SC - 1) / 2)

    @staticmethod
    def lr_M(f, r, d, e):                                  # source of an earlier picture -> the untouched 128 patch of the current picture
        return A(r, -r * f[0] + C0[0] + e[0] - d[0], -r * f[1] + C0[1] + e[1] - d[1])

    def lr_stack(self, hist, k, whole=False):
        """the current 128 patch and the registered earlier ones on its pixel grid (bicubic; whole=True: moved by whole pixels only, nothing resampled)"""
        img0, f0, Z0 = hist[-1]; p0, e, _ = lr_patch(img0, f0); out = [p0]
        for img, f, r, d in self.aligned(hist, k)[1:]:
            if whole: o = np.round(C0 - f - d + e); out.append(warp(img, A(1, o[0], o[1]), L, cv2.INTER_NEAREST))
            else: out.append(warp(img, self.lr_M(f, r, d, e), L, cv2.INTER_CUBIC))
        return out, e

    def deep(self, frames):
        """frames: list of 128 x 128 BGR (oldest first) -> 512 x 512 BGR of the last"""
        t = self.t; x = t.from_numpy(np.stack(frames)[..., ::-1].copy()).to(self.dev).permute(0, 3, 1, 2).float() / 255
        with t.no_grad():
            y = self.net(x) if self.method in ('resrgan', 'swinir') else self.net(x[None])[0, -1:]
        return (y[-1].clamp(0, 1).permute(1, 2, 0).float().cpu().numpy()[..., ::-1] * 255 + 0.5).astype(np.uint8)

    def zoom_of(self, Z):
        """enlargement of this crop: 4, or the method's _x6 / _x8 for far echoes"""
        return int(self.method.split('_x')[1]) if '_x' in self.method and Z and Z >= ZOOM_MIN_Z else SC

    def back(self, m, Z):
        """the network's map of a more enlarged crop (96 x 96 over a smaller window) -> the usual 96 x 96 map in source pixels (zero outside the window)"""
        z = self.zoom_of(Z)
        if z == SC: return m
        x0, y0, w = window(z); out = np.zeros_like(m); out[..., y0:y0 + w, x0:x0 + w] = np.stack([cv2.resize(a, (w, w), interpolation=cv2.INTER_AREA) for a in m.reshape(-1, N, N)]).reshape(m.shape[:-2] + (w, w)); return out

    def crop(self, hist):
        t0 = time.perf_counter(); out = self._crop(hist)
        if self.dev == 'cuda': self.t.cuda.synchronize()
        self.ms.append(1e3 * (time.perf_counter() - t0)); return out

    def _crop(self, hist):
        m = self.method; img, f, Z = hist[-1]; n = N * SC
        z = self.zoom_of(Z)
        if m.startswith('bilinear_x'): return warp(img, base_M(f), n, cv2.INTER_LINEAR) if z == SC else warp(img, zoom_M(f, z), n, cv2.INTER_LINEAR)
        m = m.split('_x')[0] if '_x' in m else m
        if m in ('bilinear', 'clahe', 'usm', 'gamma'):
            x = warp(img, base_M(f), n, cv2.INTER_LINEAR); return x if m == 'bilinear' else dict(clahe=clahe, usm=usm, gamma=gamma)[m](x)
        if m in ('bicubic', 'lanczos'): return warp(img, base_M(f), n, cv2.INTER_CUBIC if m == 'bicubic' else cv2.INTER_LANCZOS4)
        if m in ('resrgan', 'swinir'):
            p, e, _ = lr_patch(img, f); return from_sr(self.deep([p]), e)
        if m in ('rbvsr5', 'bvsrpp5'):
            st, e = self.lr_stack(hist, 5, whole=True); st = st[::-1]
            while len(st) < 2: st = [st[0]] + st                                    # the first picture of a track: the network needs two
            return from_sr(self.deep(st), e)
        if m in ('tden5', 'nlm5'):
            st, e = self.lr_stack(hist, 5)
            if m == 'tden5': p = np.clip(np.mean(np.stack(st).astype(np.float32), 0) + 0.5, 0, 255).astype(np.uint8)
            elif len(st) < 3: p = cv2.fastNlMeansDenoisingColored(st[0], None, 3, 3, 5, 11)
            else:
                k = len(st) if len(st) % 2 else len(st) - 1; order = st[1:k][::2][::-1] + [st[0]] + st[1:k][1::2]      # the current patch in the middle (the order in time does not matter to NLM)
                p = cv2.fastNlMeansDenoisingColoredMulti(order, len(order) // 2, len(order), None, 3, 3, 5, 11)
            if z != SC: w0 = window(z)[:2]; return warp(p, A(z, -z * (PAD + e[0] + w0[0]) + (z - 1) / 2, -z * (PAD + e[1] + w0[1]) + (z - 1) / 2), n, cv2.INTER_LINEAR)
            return from_sr(cv2.resize(p, (L * SC, L * SC), interpolation=cv2.INTER_LINEAR), e)
        k = 5 if '5' in m else 9; al = self.aligned(hist, k); ws = [warp(im, self.fine_M(fj, r, d), n, cv2.INTER_CUBIC).astype(np.float32) for im, fj, r, d in al]
        if m == 'mf_mean5': return np.clip(np.mean(ws, 0) + 0.5, 0, 255).astype(np.uint8)
        if m == 'mf_mean5_usm': return usm(np.clip(np.mean(ws, 0) + 0.5, 0, 255).astype(np.uint8))
        med = np.median(np.stack(ws), 0) if len(ws) > 2 else np.mean(ws, 0)
        if m == 'mf_med9': return np.clip(med + 0.5, 0, 255).astype(np.uint8)
        acc = np.zeros((n, n, 3), np.float32); wsum = np.zeros((n, n), np.float32); xo = np.arange(n, dtype=np.float64); pf = 0.5                 # drizzle9
        for im, fj, r, d in al:
            M = self.fine_M(fj, r, d); xs = (xo - M[0, 2]) / M[0, 0]; ys = (xo - M[1, 2]) / M[1, 1]; xi, yi = np.round(xs).astype(int), np.round(ys).astype(int)
            okx = (np.abs(xs - xi) < pf / 2) & (xi >= 0) & (xi < im.shape[1]); oky = (np.abs(ys - yi) < pf / 2) & (yi >= 0) & (yi < im.shape[0]); w = (oky[:, None] & okx[None, :]).astype(np.float32)
            acc += im[np.clip(yi, 0, im.shape[0] - 1)][:, np.clip(xi, 0, im.shape[1] - 1)].astype(np.float32) * w[..., None]; wsum += w
        out = np.where(wsum[..., None] > 0, acc / np.maximum(wsum, 1)[..., None], med)
        return np.clip(out + 0.5, 0, 255).astype(np.uint8)


# ---------------------------------------------------------------- the person score of a crop map, as crop25 / order9 read it
def boxmean(m, hp):
    w, h = max(1, int(round(.35 * hp)) | 1), max(2, int(round(.9 * hp)))
    return cv2.boxFilter(m.astype(np.float32), -1, (w, h), anchor=(w // 2, h - 1), borderType=cv2.BORDER_REPLICATE)


def score(m, hp, tv, tu, wide=False):
    """largest mean person probability over a person-sized box standing within +- tv rows / +- tu columns of the foot point -> (score, row, col);
    wide: a box as wide as it is tall (0.8 hp), for things that are not upright persons"""
    if wide:
        w = max(1, int(round(.8 * hp)) | 1); b = cv2.boxFilter(m.astype(np.float32), -1, (w, w), anchor=(w // 2, w - 1), borderType=cv2.BORDER_REPLICATE)
    else: b = boxmean(m, hp)
    y0, y1 = int(max(0, round(FY - tv))), int(min(N - 1, round(FY + tv))) + 1; x0, x1 = int(max(0, round(FX - tu))), int(min(N - 1, round(FX + tu))) + 1
    g = b[y0:y1, x0:x1]; y, x = np.unravel_index(int(np.argmax(g)), g.shape); return float(g[y, x]), int(y + y0), int(x + x0)


# ---------------------------------------------------------------- in the pipeline: in front of the far crop's network
def install(V, method, zmax=None, zmin=None):
    """Variant hook: crop25.FarCrop hands its bilinear crops to self.net; here they are cut again by `method` from the same picture and foot points
    (and the earlier pictures of the same echo). zmax / zmin move the range in which the second look is taken (crop25: 200-700 m)."""
    import crop25 as C
    assert (C.N, C.SC, C.FX, C.FY) == (N, SC, FX, FY)
    if zmax: C.Z_MAX = float(zmax)
    if zmin: C.Z_MIN = float(zmin)
    if getattr(C.FarCrop, '_sr12', None): return
    enh = Enhancer(method); orig = C.FarCrop.__call__; V._sr12 = enh

    class Net:
        def __init__(s, inner, far): s.inner, s.far, s.hist = inner, far, collections.deque(maxlen=9)
        def __getattr__(s, k): return getattr(s.inner, k)

        def __call__(s, crops):
            image, view, objs = s.far._sr12_ctx; n = s.far.stats['frames']
            near = sorted((o for o in objs if o['confirmed'] and C.Z_MIN <= o['z_cam'] <= C.Z_MAX), key=lambda o: o['z_cam'])[:C.MAX_TRACKS]; assert len(near) == len(crops)
            feet = {}
            for o in near:
                v = view.row_of(o['z_cam']); feet[o['tid']] = ((view.centre_at(v)[0], v), o['z_cam'])
            if s.hist and s.hist[-1][0] != n - 1: s.hist.clear()                    # a gap: start again
            s.hist.append((n, image, feet))
            if method == 'bilinear': return s.inner(crops)
            out = s.inner([enh.crop([(im, ft[o['tid']][0], ft[o['tid']][1]) for _, im, ft in s.hist if o['tid'] in ft]) for o in near])
            if '_x' in method:
                out = [enh.back(np.asarray(m), o['z_cam']) for m, o in zip(out, near)]
                if getattr(s.inner, 'rail10', None) is not None: s.inner.rail10 = [enh.back(np.asarray(m), o['z_cam']) for m, o in zip(s.inner.rail10, near)]      # step 10 reads the crop's rail map from the same pass
                out = np.stack(out) if len(out) else out
            return out

    def call(self, image, view, objs, odo, t_exp, persons):
        self._sr12_ctx = (image, view, objs)
        if not isinstance(self.net, Net): self.net = Net(self.net, self)
        return orig(self, image, view, objs, odo, t_exp, persons)
    C.FarCrop.__call__ = call; C.FarCrop._sr12 = method
