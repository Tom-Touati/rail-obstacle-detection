"""Is there repeatable detail above what one frame shows? Far, textured 48 x 48 patches of the ride (rows 250-400), frame i against i-1 ... i-3.
Local shift by iterated phase fit at low frequencies (|f| < 0.2 cycles per px), then an ideal (Fourier) shift and the coherence of the two patches per frequency band,
split by the fractional part of the shift. With aliasing the fine band agrees at shifts near 0 and disagrees near 0.5 px; without aliasing the shift does not matter."""
import glob, os, sys
import cv2, numpy as np
F = sorted(glob.glob(sys.argv[1] + '/frames/*.jpg')); N = 48; w = np.outer(np.hanning(N), np.hanning(N)); fx = np.fft.fftfreq(N)[None]; fy = np.fft.fftfreq(N)[:, None]; R = []
MODE = sys.argv[2] if len(sys.argv) > 2 else 'ride'                            # controls: 'alias' = every second pixel kept (aliased on purpose), 'clean' = blurred first
D = 1 if MODE == 'ride' else 2


def rd(i):
    g = cv2.imread(F[i], 0).astype(np.float32)
    return g if D == 1 else (g if MODE == 'alias' else cv2.GaussianBlur(g, (0, 0), 1.0))[::2, ::2]


rng = np.random.RandomState(0); ii = rng.choice(np.arange(4, len(F)), 260, replace=False)
for i in ii:
    a = rd(i)
    for lag in (1, 2):
        b = rd(i - lag)
        for _ in range(14):
            x, y = rng.randint(200 // D, (1280 - 200) // D - N), rng.randint(250 // D, 400 // D - N); A = a[y:y + N, x:x + N]
            if np.abs(cv2.Laplacian(A, cv2.CV_32F)).mean() < 8: continue
            x0, y0 = x, y; d = np.zeros(2); ok = False
            r = cv2.matchTemplate(b[y - 12:y + N + 12, x - 12:x + N + 12], A, cv2.TM_CCOEFF_NORMED); _, m, _, p = cv2.minMaxLoc(r)
            if m < .8 or not (0 < p[0] < 24 and 0 < p[1] < 24): continue
            x0, y0 = x + p[0] - 12, y + p[1] - 12; B = b[y0:y0 + N, x0:x0 + N]; FA = np.fft.fft2((A - A.mean()) * w); FB = np.fft.fft2((B - B.mean()) * w); lo = (np.hypot(fx, fy) < .2) & (np.hypot(fx, fy) > 0); C = FA * np.conj(FB)
            for _k in range(6):                                              # FA = FB * exp(2 pi i (fx dx + fy dy))
                ph = np.angle(C * np.exp(-2j * np.pi * (fx * d[0] + fy * d[1])))[lo]; W = np.abs(C)[lo]; G = 2 * np.pi * np.stack([np.broadcast_to(fx, (N, N))[lo], np.broadcast_to(fy, (N, N))[lo]], 1); d = d + np.linalg.lstsq(G * W[:, None], ph * W, rcond=None)[0]
            if np.abs(d).max() > 1.0: continue
            FB2 = FB * np.exp(2j * np.pi * (fx * d[0] + fy * d[1]))
            if np.abs(d).max() < .05 and lag == 1 and p == (12, 12): still = 1
            else: still = 0
            for ax, (f1, f2) in enumerate(((fx, fy), (fy, fx))):
                for k, (l, h) in enumerate(((.05, .15), (.15, .25), (.25, .35), (.35, .45), (.45, .51))):
                    q = (np.abs(f1) >= l) & (np.abs(f1) < h) & (np.abs(f2) < .12); R.append((lag, ax, k, d[ax], still, (FA[q] * np.conj(FB2[q])).real.sum(), (np.abs(FA[q]) ** 2).sum(), (np.abs(FB2[q]) ** 2).sum(), i))
R = np.array(R); print(MODE, 'patch pairs', len(R) // 10, 'still', R[:, 4].mean())
for ax in (0, 1):
    for nm, lo, hi in (('|shift| 0.0-0.12', 0, .12), ('0.12-0.25', .12, .25), ('0.25-0.38', .25, .38), ('0.38-0.5', .38, .5)):
        c = []
        for k in range(5):
            fr = np.abs(R[:, 3] - np.round(R[:, 3])); q = (R[:, 1] == ax) & (R[:, 2] == k) & (R[:, 4] == 0) & (fr >= lo) & (fr < hi); s = R[q]; pr = s[:, 6] + s[:, 7]; nr = 2 * s[:, 5] / pr; c.append(np.median(nr))
        print('xy'[ax], nm, 'n', q.sum(), 'agreement per band .05-.15 .15-.25 .25-.35 .35-.45 .45-.5:', np.round(c, 2))
    P = [np.median(R[(R[:, 1] == ax) & (R[:, 2] == k)][:, 6]) for k in range(5)]; print('   power per band relative to the first', np.round(np.array(P) / P[0], 4))
