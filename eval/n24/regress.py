"""regression check of the fast version on the already used test material: same scoring procedure (scale and lines from the same development runs), verdicts side by side.
usage: regress.py old_dev_tag old_test_tag fast_tag [bands per place]"""
import sys, io, contextlib
import final as F_, ana, ana2
from final import *
SH12 = list(C.SHAPES); _seq = ana.seq; HERE = os.path.dirname(os.path.abspath(__file__))
def mode(fast):
    def s(n):
        G = _seq(n); G.ds *= float(os.environ.get('N24_DS', 2)) if fast else 1; return G
    C.SHAPES[:] = SH12[:7] if fast else SH12; F_.seq = s
def scales(fast, tag):
    """final.freeze, into memory"""
    R = {}
    for dom, names in (('rg', DEV_RG), ('ride', DEV_RIDE)):
        w = 5. if dom == 'ride' else 1.; D = {n: get(tag, n)[:4] for n in names}; Z = {n: zones(D[n][0], D[n][1], D[n][2], dom == 'ride') for n in names}; P = {}
        for kind in ('corr', 'energy', 'flat'):
            for b in range(3): A = np.concatenate([D[n][3][kind][b][:, Z[n][0] | Z[n][1]] for n in names], 1); P[kind, b] = scale(A[:, np.isfinite(A).all(0)])
        R[dom] = P, [float(np.percentile(np.concatenate([wmax(total0(D[n][3], P, u), D[n][1], w, Z[n][0] | Z[n][1]) for n in names]), 99)) for u in (2, 1, 0)]
    return R
def run(fast, dev, tag):
    mode(fast); R = scales(fast, dev); out = {}; info = {}
    for dom, names, base in (('rg', TEST_RG, None), ('ride', PASTE, 'rideall'), ('rideobj', ['rideall'], 'rideall')):
        P, L = R['rg' if dom == 'rg' else 'ride']; ride = dom != 'rg'; w = 5. if ride else 1.; D = {n: get(tag, n) for n in set(names + ([base] if base else []))}
        for i, u in enumerate((2, 1, 0)):
            tt = {n: total0(D[n][3], P, u) for n in D}; cl = []; sw = []
            for n in ([base] if base else names): z = zones(D[n][0], D[n][1], D[n][2], ride); m = z[0] & (D[n][1] < 915) if ride else z[0]; cl.append(wmax(tt[n], D[n][1], w, m)); sw.append(wmax(tt[n], D[n][1], w, z[1]))
            cl, sw = np.concatenate(cl), np.concatenate(sw); t = np.percentile(cl, 99); info[dom, i] = (t, L[i], 100 * (cl > L[i]).mean(), 100 * (sw > t).mean())
            for n in names:
                G, S, T, K, o = D[n]
                for q, (p, la, h) in T.items():
                    k = (abs(S - p) <= w) & np.isfinite(tt[n]); k3 = (abs(S - p) <= 3 * w) & np.isfinite(tt[n]); out[dom, n, q, i] = (float(tt[n][k].max()), tt[n][k].max() > t, tt[n][k].max() > L[i], float(S[k3][np.argmax(tt[n][k3])] - p)) if k.any() else None
    return out, info
if __name__ == '__main__':
    a, ia = run(False, sys.argv[1], sys.argv[2]); b, ib = run(True, sys.argv[3], sys.argv[3]); LEVEL = ('early', 'DECIDING', 'late')
    for k in ia: print('%-8s %-9s 1 %% line old %.2f fast %.2f | fixed line old %.2f fast %.2f | clear over fixed line old %.1f %% fast %.1f %% | switch places over 1 %% line old %.1f %% fast %.1f %%' % (k[0], LEVEL[k[1]], ia[k][0], ib[k][0], ia[k][1], ib[k][1], ia[k][2], ib[k][2], ia[k][3], ib[k][3]))
    for dom in ('rg', 'ride'):
        for i in range(3):
            K = [k for k in a if k[0] == dom and k[3] == i and not ('stroller' in k[2] or k[1] == 'rg47')]; g = lambda x, j: x is not None and bool(x[j]); e = lambda r: np.median([r[k][3] for k in K if g(r[k], 1)] or [np.nan])
            print('%-5s %-9s found at 1 %%: old %d fast %d of %d | at the fixed line: old %d fast %d | distance error old %+.1f fast %+.1f | changed: %s' % (dom, LEVEL[i], sum(g(a[k], 1) for k in K), sum(g(b[k], 1) for k in K), len(K), sum(g(a[k], 2) for k in K), sum(g(b[k], 2) for k in K), e(a), e(b),
                  '; '.join('%s %s %.2f->%.2f' % (k[2], 'lost' if g(a[k], 1) else 'gained', a[k][0] if a[k] else np.nan, b[k][0] if b[k] else np.nan) for k in K if g(a[k], 1) != g(b[k], 1)) or 'none')); print('      changed at the fixed line:', '; '.join('%s %.2f->%.2f' % (k[2], a[k][0] if a[k] else np.nan, b[k][0] if b[k] else np.nan) for k in K if g(a[k], 2) != g(b[k], 2)) or 'none')
    for k in b:
        if k[0] == 'rideobj' and k[3] < 2: print('report only', k[2], LEVEL[k[3]], a[k] and round(a[k][0], 2), '->', b[k] and round(b[k][0], 2))
    json.dump({'%s|%d' % k: v[1] for k, v in ib.items()}, open(HERE + '/lines_fast.json', 'w'))
