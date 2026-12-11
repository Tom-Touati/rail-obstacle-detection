"""anchored track line for RailGoerl24, after v26 railaxis model A1: offset and heading are constants of the mounting, only the curvature is free per frame
(read from the rail mask, close to the neighbouring frames). Label-free. Writes line_<id>.npz: x0, th, k per frame."""
from data import *
Z = np.geomspace(3.8, 28, 60); KS = np.linspace(-1 / 45, 1 / 45, 91); HALF = .85
def rails(G): return [cv2.imread(f"{G.D['seg']}/rail/{q}.png", 0) >= 128 for q in G.stems]
def table(m, G, x0, th):
    """score of every curvature for one frame"""
    x = x0 + th * Z[None] + KS[:, None] * Z[None] ** 2 / 2; px = G.f / Z; u = 640 + x * px; v = np.clip(np.round(G.vh + G.F / Z).astype(int), 0, 719); s = 0
    g = lambda q: m[v[None], np.clip(np.round(q).astype(int), 0, 1279)]
    for e in (-1, 1): s = s + (g(u + e * (HALF - .12) * px) & ~g(u + e * (HALF + .18) * px))
    return s.mean(1) / 2 + (g(u) & g(u - .4 * px) & g(u + .4 * px)).mean(1)
if __name__ == '__main__':
    for grp in sys.argv[1:]:
        ids = grp.split(','); Gs = [Goerl(r) for r in ids]; M = {g.rid: rails(g) for g in Gs}; best = (-1, 0, 0)
        for x0 in np.arange(-.3, .5, .05):
            for th in np.arange(-.03, .031, .006): q = np.mean([table(M[g.rid][k], g, x0, th).max() for g in Gs for k in range(0, g.n, max(1, g.n // 12))]); best = max(best, (q, x0, th))
        _, x0, th = best
        for g in Gs:
            E = np.array([table(m, g, x0, th) for m in M[g.rid]]); pen = 1.2 * abs(KS[None] - KS[:, None]) * 45 / 2; n = len(E); A = E[0].copy(); B = []      # smoothest path through the frames (offline line; the live one is causal)
            for i in range(1, n): q = A[:, None] - pen; B.append(q.argmax(0)); A = q.max(0) + E[i]
            p = [int(A.argmax())]
            for b in B[::-1]: p.append(int(b[p[-1]]))
            k = KS[np.array(p[::-1])]; np.savez(f'{SC}/line_{g.rid}.npz', x0=x0, th=th, k=k); print(g.rid, 'x0 %.2f th %.3f score %.2f' % (x0, th, best[0]), 'curvature', np.round(k[::max(1, n // 12)], 4), flush=True)
