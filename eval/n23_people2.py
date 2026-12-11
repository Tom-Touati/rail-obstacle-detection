"""N23 report-only: how much of the persons' foot offset at 85-285 m is the track itself (hindsight truth) and how much each causal version explains."""
from n23_score import *
p = np.load(os.path.join(OUT, 'people.npy')); S = [1141.96, 1166.45]; th = np.nancumsum(ROT[:, 0, 1])
ok = (R[:, :, 2] > .4) & (R[:, :, 2] - R[:, :, 3] > .08) & (R[:, :, 4] == 0); g = np.where(ok, R[:, :, 0], np.nan) - th          # persons' stretch not left out here
def smooth(x): return np.array([np.nanmedian(x[max(0, i - 5):i + 6]) if np.isfinite(x[max(0, i - 5):i + 6]).any() else np.nan for i in range(N)])
g = np.array([smooth(x) for x in g]) + th
z = np.load(os.path.join(OUT, 'S.npz')); W = z['S'] - th; ZB = list(z['ZB'])
def last(x, n):
    y = np.full(N, np.nan); h = []
    for i in range(N):
        if np.isfinite(x[i]): h.append(x[i])
        if h: y[i] = np.median(h[-n:])
    return y
a, b = [last(W[ZB.index(q)], 50) + th for q in (100, 200)]; E2 = np.array([a + (b - a) * np.clip((Z - 100) / 100, 0, 1.5) for Z in ZS])
h = {'A INS (v25)': np.broadcast_to(B[:, 2], G.shape), 'hindsight truth': g, 'width near+far (E)': E2 - .6}
for t in ('Bfull', 'Sfull'):
    q = np.load(os.path.join(OUT, f'run_{t}.npz')); h[t] = np.array([q['H'][:, list(q['Z']).index(Z)] for Z in ZS])
for lo, hi in ((85, 150), (150, 285), (85, 285)):
    for n, H in h.items():
        e = []
        for i, w, v, u in p:
            Z = S[int(w)] - odo[int(i)]; c = H[:, int(i)]; m = np.isfinite(c)
            if lo <= Z < hi and m.sum() > 1 and ZS[m].min() <= Z * 1.15 and ZS[m].max() >= Z * .85: e.append(v - np.interp(Z, ZS[m], c[m]) - F / Z)
        if e: print(f'{lo}-{hi} m {n:20s} n {len(e):3d} foot lower by {np.median(e):+.1f} rows, sd {np.std(e):.1f}')
