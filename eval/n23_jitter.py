"""N23 diagnostic (not in the frozen rule): fast and slow part of the row error. Fast = error minus its own 5 s running median at the same distance."""
from n23_score import *
def split(H):
    E = G - np.broadcast_to(H, G.shape); out = []
    for s in (DEV, CHK):
        fast = []
        for k in SEL:
            e = E[k, s]; m = np.array([np.nanmedian(e[max(0, i - 12):i + 13]) if np.isfinite(e[max(0, i - 12):i + 13]).sum() > 8 else np.nan for i in range(len(e))]); fast.append(e - m)
        x = np.concatenate(fast); out += [np.nanstd(x), np.nanpercentile(np.abs(x), 95)]
    return out
rows = {'A INS (v25)': B[:, 2], 'static row': np.full(N, 355.3)}
for t in ('Bfull', 'Sfull'):
    z = np.load(os.path.join(OUT, f'run_{t}.npz')); q = list(z['Z']); rows[t] = np.array([z['H'][:, q.index(Z)] for Z in ZS])
for n, H in rows.items():
    a = split(H); print(f'{n:14s} fast part: choosing sd {a[0]:.2f} p95 {a[1]:.2f} | check sd {a[2]:.2f} p95 {a[3]:.2f}')
# jumps within 2 s: largest change of the horizon over 10 frames, against the truth's own
g = np.nanmedian(G[SEL], 0); h = {n: (H if H.ndim == 1 else H[list(ZS).index(170.)]) for n, H in rows.items()}; h['truth (median)'] = g
for n, x in h.items():
    d = np.abs(x[10:] - x[:-10]); print(f'{n:14s} change within 2 s: p50 {np.nanmedian(d):.1f} p95 {np.nanpercentile(d, 95):.1f} max {np.nanmax(d):.1f}')
