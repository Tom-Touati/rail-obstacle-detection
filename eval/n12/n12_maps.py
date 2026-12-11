"""N12: person and thing maps of the same segmenter for differently built x4 crops. GPU.
    python eval/n12/n12_maps.py <far_set.pkl | n6_set.pkl> outdir --arch DIR --weights DIR --methods one vsr1 vsr5 ... [--groups real fresh] [--images]
one    newest frame, bilinear x4 (v25's crop)                      onec   newest frame, cubic x4
wie1   newest frame, cubic + the measured sharpening (below)       wieN   N aligned frames, kernel-weighted merge on the x4 grid (Wronski et al. 2019, without raw data) + sharpening
vsrN   BasicVSR++ on the last N frames, output of the newest one   vsrcN  control: the same network, the newest frame repeated N times (no new information)
gan    Real-ESRGAN on the newest frame (shown because it invents detail)
Sharpening: Wiener gain from the ride camera's measured edge response (physics_edges.py) and the measured agreement of frames per frequency (physics_alias.py); no detector score was used."""
import argparse, os, pickle, sys, time
import cv2
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
import v25_far_gpu as V  # noqa: E402
import torch  # noqa: E402
import sr_models  # noqa: E402
cv2.setNumThreads(1); torch.set_num_threads(1)
N_, SC = V.N_, V.SC
F_PTS = np.array([0, .1, .2, .3, .4, .48, .55]); MTF = np.array([1, 1.02, 1.1, .85, .37, .14, .0]); AGREE = np.array([.97, .96, .89, .79, .54, .2, .0])      # ride: response and frame-to-frame agreement, cycles per source px
KSIG, GMAX = 0.35, 3.0                                                        # merge kernel (source px), largest gain


def mats(w):
    M = w['M']['klt'] if isinstance(w['M'], dict) else w['M']; c = np.linalg.inv(M[0]) @ [48, 70, 1]; O = V.shift(48 - c[0], 70 - c[1]) @ np.linalg.inv(M[0]); return [O @ m for m in M]


def gain(n):
    """Wiener gain on the x4 grid for n merged frames, with the merge kernel's own blur undone"""
    f = np.hypot(np.fft.fftfreq(N_ * SC)[None], np.fft.fftfreq(N_ * SC)[:, None]) * SC; a = np.interp(f, F_PTS, AGREE, right=0); H = np.interp(f, F_PTS, MTF, right=0) * (np.exp(-2 * (np.pi * f * KSIG) ** 2) if n > 1 else 1.0)
    snr = n * a / np.maximum(1 - a, 1e-3); G = np.where(H > 1e-3, 1 / np.maximum(H, 1e-3), 0) * snr / (1 + snr); lowpass = np.where(f < .5, 1.0, 0.0); return np.minimum(G, GMAX) * lowpass


def wiener(x, n):
    G = gain(n)[:, :, None]; p = 32; y = cv2.copyMakeBorder(x, p, p, p, p, cv2.BORDER_REFLECT_101); f = np.hypot(np.fft.fftfreq(y.shape[1])[None], np.fft.fftfreq(y.shape[0])[:, None]) * SC; g = np.interp(f, np.fft.fftshift(np.fft.fftfreq(N_ * SC) * SC)[N_ * SC // 2:], gain(n)[0, :N_ * SC // 2], right=0)
    return np.real(np.fft.ifft2(np.fft.fft2(y, axes=(0, 1)) * g[:, :, None], axes=(0, 1)))[p:-p, p:-p].astype(np.float32)


def kernel_merge(P, T, wt):
    """every source pixel of every frame lands at its sub-pixel place on the x4 grid with a Gaussian of KSIG source px; normalised by the weights"""
    S = N_ * SC; num, den = np.zeros((S, S, 3), np.float32), np.zeros((S, S), np.float32)
    for p, t, a in zip(P, T, wt):
        if a <= 0:
            continue
        h = p.shape[0]; A = V.UP @ t; yy, xx = np.mgrid[:h, :h]; X = A[0, 0] * xx + A[0, 1] * yy + A[0, 2]; Y = A[1, 0] * xx + A[1, 1] * yy + A[1, 2]; ok = (X > 1) & (X < S - 2) & (Y > 1) & (Y < S - 2); X, Y, c = X[ok], Y[ok], p[ok]; x0, y0 = np.floor(X).astype(int), np.floor(Y).astype(int)
        for dy in (0, 1):
            for dx in (0, 1):
                k = a * (1 - np.abs(X - x0 - dx)) * (1 - np.abs(Y - y0 - dy)); i = (y0 + dy) * S + x0 + dx; den += np.bincount(i, k, S * S).reshape(S, S).astype(np.float32)
                for q in range(3):
                    num[:, :, q] += np.bincount(i, k * c[:, q], S * S).reshape(S, S).astype(np.float32)
    s = KSIG * SC; num, den = cv2.GaussianBlur(num, (0, 0), s), cv2.GaussianBlur(den, (0, 0), s); return num / np.maximum(den, 1e-6)[:, :, None]


class Maker:
    def __init__(self, a):
        W = lambda s: os.path.join(a.weights, [f for f in os.listdir(a.weights) if f.startswith(s)][0]); m = ' '.join(a.methods); self.vsr = sr_models.basicvsrpp(a.arch, W('basicvsr')) if 'vsr' in m else None; self.gan = sr_models.realesrgan(a.arch, W('RealESRGAN')) if 'gan' in m else None; self.t = 0.0

    def net(self, jobs, gan=False):
        """jobs: list of (frames oldest first, matrices); whole-pixel crops of the raw patches go in, the output of the newest frame is moved to the crop geometry at x4"""
        X = []; O = []; Q = 112
        for fr, T in jobs:
            for p, t in zip(fr, T):
                c = np.linalg.inv(t) @ [47.5, 47.5, 1]; x, y = [int(np.clip(round(v + .5) - Q // 2, 0, p.shape[0] - Q)) for v in c[:2]]; X.append(p[y:y + Q, x:x + Q])
            O.append((V.UP @ T[-1] @ V.shift(x, y) @ np.linalg.inv(V.UP))[:2])
        x = torch.from_numpy(np.stack(X)[..., ::-1].copy()).cuda().permute(0, 3, 1, 2).float() / 255
        with torch.no_grad(), torch.autocast('cuda', torch.float16):
            torch.cuda.synchronize(); t0 = time.time(); o = self.gan(x) if gan else self.vsr(x.view(len(jobs), -1, 3, Q, Q))[:, -1]; o = (o.float().clamp(0, 1) * 255).permute(0, 2, 3, 1).cpu().numpy()[..., ::-1]; self.t += time.time() - t0
        return [cv2.warpAffine(np.ascontiguousarray(i), A, (N_ * SC, N_ * SC), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE) for i, A in zip(o, O)]

    def batch(self, ws, m):
        if m[:3] not in ('vsr', 'gan'):
            return [self.make(w, m) for w in ws]
        J = []
        for w in ws:
            F, T = w['frames'], mats(w); n = 1 if m == 'gan' else int(m.lstrip('vsrc')); J.append(([F[0]] * n, [T[0]] * n) if 'c' in m or m == 'gan' else (F[:n][::-1], T[:n][::-1]))
        return [np.clip(x + .5, 0, 255).astype(np.uint8) for k in range(0, len(J), 8) for x in self.net(J[k:k + 8], m == 'gan')]

    def make(self, w, m):
        F, T = w['frames'], mats(w); f0 = F[0].astype(np.float32)
        if m == 'one':
            x = V.up(f0, T[0])
        elif m.startswith('old'):                                               # an older frame in the newest frame's geometry, for the mean of 3 maps on N6's set
            x = V.up(F[int(m[3:])].astype(np.float32), T[int(m[3:])])
        elif m == 'onec':
            x = V.up(f0, T[0], cv2.INTER_CUBIC)
        elif m == 'wie1':
            x = wiener(V.up(f0, T[0], cv2.INTER_CUBIC), 1)
        elif m.startswith('wie'):
            n = min(int(m[3:]), len(F)); P = [f.astype(np.float32) for f in F[:n]]; wt = V.weights([V.up(p, t) for p, t in zip(P, T)]); x = wiener(kernel_merge(P, T[:n], wt), int((wt > 0).sum()))
        return np.clip(x + .5, 0, 255).astype(np.uint8)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('set'); ap.add_argument('out'); ap.add_argument('--arch', required=True); ap.add_argument('--weights', required=True); ap.add_argument('--methods', nargs='+', required=True); ap.add_argument('--groups', nargs='*'); ap.add_argument('--images', action='store_true'); a = ap.parse_args()
    W = pickle.load(open(a.set, 'rb')); ix = [i for i, w in enumerate(W) if not a.groups or w.get('group') in a.groups]; ix = [i for i in ix if not a.groups or len(W[i]['frames']) >= 3]; os.makedirs(a.out, exist_ok=True); np.save(os.path.join(a.out, 'index.npy'), ix); mk = Maker(a); net = None if a.images else V.Net()
    for m in a.methods:
        t0 = time.time(); mk.t = 0.0; cpu = 0.0; maps = []; keep = []
        for q in range(0, len(ix), 16):
            t1 = time.time(); ims = mk.batch([W[i] for i in ix[q:q + 16]], m); cpu += time.time() - t1
            if a.images:
                keep += ims
            else:
                maps.append(net.maps(ims).astype(np.float16))
        np.save(os.path.join(a.out, ('img_' if a.images else '') + m + '.npy'), np.stack(keep) if a.images else np.concatenate(maps)[:, None])
        print(f'{m}: {len(ix)} windows, merge + SR {1000 * cpu / len(ix):.0f} ms per crop (SR network {1000 * mk.t / len(ix):.0f} ms), wall {time.time() - t0:.0f} s, peak {torch.cuda.max_memory_allocated() / 2 ** 30:.2f} GB', flush=True)


if __name__ == '__main__':
    main()
