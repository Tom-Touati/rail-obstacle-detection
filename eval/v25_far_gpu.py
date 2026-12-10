"""v25 FAR set on the GPU: person and non-background probability maps (96 x 96, one cell = one source px) per window, frame and method.
    python eval/v25_far_gpu.py far_set.pkl maps_dir --methods whole crop c:klt:3 ... [--roll K]
whole: last frame, whole image. crop: each of the 10 frames on its own. c/med/nlm/d:<geometry>:<N>: merged image of N frames ending at frame k, for k = 0..K-1 (K = 1
unless --roll), in the pixel geometry of frame k (its own predicted foot at (48, 70)). Files: <maps_dir>/<method>.npy, float16 [window, k, (person, thing), 96, 96].
"""
import argparse, os, pickle, sys, time
import cv2
import numpy as np
PKG = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, os.path.join(PKG, 'solution_v25'))
from camera import _bg_lut, _person_lut, MODEL  # noqa: E402

SC = 4; N_ = 96; UP = np.array([[SC, 0, (SC - 1) / 2], [0, SC, (SC - 1) / 2], [0, 0, 1]], float)
shift = lambda x, y: np.array([[1, 0, x], [0, 1, y], [0, 0, 1]], float)


class Net:
    def __init__(self):
        import torch
        from transformers import AutoImageProcessor, Mask2FormerForUniversalSegmentation
        self.t = torch; pr = AutoImageProcessor.from_pretrained(MODEL); f = lambda v: torch.tensor(v).view(1, 3, 1, 1).cuda()
        self.mean, self.std = f(pr.image_mean), f(pr.image_std); self.m = Mask2FormerForUniversalSegmentation.from_pretrained(MODEL).cuda().half().eval(); self.sec, self.n = 0.0, 0
        self.p, self.b = [torch.tensor(x[:65].astype(np.float32)).cuda() for x in (_person_lut, _bg_lut)]

    def maps(self, bgr, size=None):
        """BGR uint8 images of one size -> (B, 2, H, W) person and thing probability (class scores normalised per pixel), H, W = size or the mask size"""
        t = self.t; x = t.from_numpy(np.stack(bgr)[:, :, :, ::-1].copy()).cuda().permute(0, 3, 1, 2).float() / 255
        with t.no_grad():
            t.cuda.synchronize(); t0 = time.time()
            o = self.m(pixel_values=((x - self.mean) / self.std).half()); c = o.class_queries_logits.float().softmax(-1)[..., :-1]; m = o.masks_queries_logits.float()
            if size:
                m = t.nn.functional.interpolate(m, size=size, mode='bilinear', align_corners=False)
            s = t.einsum('bqc,bqhw->bchw', c, m.sigmoid()); s = s / s.sum(1, keepdim=True).clamp(min=1e-6); n = s.shape[1]
            out = t.stack([t.einsum('bchw,c->bhw', s, self.p[:n]), 1 - t.einsum('bchw,c->bhw', s, self.b[:n])], 1).cpu().numpy()
            self.sec += time.time() - t0; self.n += len(x)
        return out


def up(patch, T, interp=cv2.INTER_LINEAR):
    return cv2.warpAffine(patch, (UP @ T)[:2], (N_ * SC, N_ * SC), flags=interp, borderMode=cv2.BORDER_REPLICATE)


def weights(ws):
    """Photometric residual (low-passed) of each aligned frame against the newest, and relative sharpness (prereg I4)."""
    if len(ws) == 1:
        return np.ones(1)
    g = [cv2.cvtColor(np.clip(w, 0, 255).astype(np.uint8), cv2.COLOR_BGR2GRAY).astype(np.float32) for w in ws]; lo = [cv2.GaussianBlur(x, (0, 0), 4) for x in g]; lo = [x - x.mean() for x in lo]
    r = np.array([np.sqrt(np.mean((x - lo[0]) ** 2)) for x in lo]); sh = np.array([cv2.Laplacian(cv2.GaussianBlur(x, (0, 0), 2), cv2.CV_32F).std() for x in g])
    w = np.exp(-0.5 * (r / max(np.median(r[1:]), 1e-6)) ** 2) * np.minimum(1, sh / max(sh[0], 1e-6)); w[0] = 1.0; w[w < 0.5 * w.max()] = 0
    return w / w.sum()


def superres(patches, Ts, w, iters=8, psf=0.5, lam=1.0):
    """Iterative back-projection on the x4 grid: X such that blurred and resampled X reproduces every frame."""
    X = sum(wj * up(p, T, cv2.INTER_CUBIC) for wj, p, T in zip(w, patches, Ts)); h = patches[0].shape[0]
    inv = [np.linalg.inv(UP @ T) for T in Ts]; mask = [cv2.warpAffine(np.ones((N_ * SC, N_ * SC), np.float32), i[:2], (h, h)) > 0.999 for i in inv]
    for _ in range(iters):
        B = cv2.GaussianBlur(X, (0, 0), psf * SC); G = 0
        for wj, p, T, i, mk in zip(w, patches, Ts, inv, mask):
            if wj > 0:
                e = (p - cv2.warpAffine(B, i[:2], (h, h), flags=cv2.INTER_LINEAR)) * mk[:, :, None]; G = G + wj * up(e, T)
        X = X + lam * G
    return X


def merged(w, meth, k):
    kind, geo, n = meth.split(':'); n = int(n); M = w['M'][geo]; c = np.linalg.inv(M[k]) @ [48, 70, 1]; O = shift(48 - c[0], 70 - c[1]) @ np.linalg.inv(M[k])
    if kind.startswith('inj'):                                     # smearing dose: extra shift per past frame, sd in source px
        r = np.random.RandomState(len(w['name']) * 1000 + int(10 * w['Z'])); sd = float(kind[3:]); M = [m if j == k else shift(*r.normal(0, sd, 2)) @ m for j, m in enumerate(M)]
    js = range(k, k + n); P_ = [w['frames'][j].astype(np.float32) for j in js]; T = [O @ M[j] for j in js]; U = [up(p, t) for p, t in zip(P_, T)]
    if kind == 'med':
        x = np.median(np.stack(U), 0)
    else:
        wt = weights(U); x = superres(P_, T, wt) if kind == 'd' else sum(a * b for a, b in zip(wt, U))
    x = np.clip(x + .5, 0, 255).astype(np.uint8)
    return cv2.fastNlMeansDenoisingColored(x, None, 3, 3, 7, 15) if kind == 'nlm' else x


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('set'); ap.add_argument('out'); ap.add_argument('--methods', nargs='+'); ap.add_argument('--roll', type=int, default=1); a = ap.parse_args()
    W = pickle.load(open(a.set, 'rb')); os.makedirs(a.out, exist_ok=True); net = Net(); NF = len(W[0]['frames'])
    for m in a.methods:
        t0 = time.time(); net.sec = net.n = 0; K = NF if m == 'crop' else (1 if m == 'whole' else min(a.roll, NF - int(m.split(':')[2]) + 1)); out = np.zeros((len(W), K, 2, N_, N_), np.float16); buf = []; cpu = 0.0
        if m == 'whole':
            for i, w in enumerate(W):
                im = cv2.imdecode(w['whole'][0], 1); f = w['whole'][1]; H = im.shape[0]
                p = net.maps([im[:H // 32 * 32] if H % 32 == 0 else cv2.resize(im, (1280, 704), interpolation=cv2.INTER_AREA)], (H, im.shape[1]))[0]
                for c in (0, 1):
                    out[i, 0, c] = cv2.warpAffine(p[c], shift(48 - f[0], 70 - f[1])[:2], (N_, N_), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        else:
            def flush():
                if buf:
                    for (i, k), p in zip([b[0] for b in buf], net.maps([b[1] for b in buf])):
                        out[i, k] = p
                    buf.clear()
            for i, w in enumerate(W):
                for k in range(K):
                    t1 = time.time()
                    if m == 'crop':
                        c = np.linalg.inv(w['M']['klt'][k]) @ [48, 70, 1]; im = np.clip(up(w['frames'][k].astype(np.float32), shift(48 - c[0], 70 - c[1])) + .5, 0, 255).astype(np.uint8)
                    else:
                        im = merged(w, m, k)
                    cpu += time.time() - t1; buf.append(((i, k), im))
                    if len(buf) == 16:
                        flush()
            flush()
        np.save(os.path.join(a.out, m.replace(':', '_') + '.npy'), out); print(f'{m}: {net.n} images, GPU {1000 * net.sec / net.n:.1f} ms per image, CPU merge {1000 * cpu / max(1, net.n):.1f} ms, wall {time.time() - t0:.0f} s', flush=True)


if __name__ == '__main__':
    main()
