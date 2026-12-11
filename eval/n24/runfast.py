"""as run.py, with fast.py. usage: runfast.py out_tag step seq...  (places every 2 m on the ride, every 0.5 m on RailGoerl24)"""
import sys, time, pickle
from data import *; import fast as FA
from run import seq, moving, PE
def job(a):
    n, ks = a; G = seq(n); G.ds *= float(os.environ.get('N24_DS', 2)); cache = {}; out = []; zmin, zmax = G.bands[0][0] * .88, G.bands[2][1] * 1.6
    def st(k):
        if k not in cache:
            if len(cache) > 90: cache.pop(next(iter(cache)))
            im = cv2.imread(G.path(k)); t = time.perf_counter(); cache[k] = (FA.Strip(im, G.view(k), zmin, zmax), time.perf_counter() - t)
        return cache[k][0]
    for k in ks:
        v = G.view(k); lim = G.lim; S = np.arange(np.ceil((G.odo[k] + G.lo) / G.ds) * G.ds, G.odo[k] + G.hi, G.ds); z = S - G.odo[k]
        for b, (a0, a1) in enumerate(G.bands):
            sel = (z >= a0) & (z < a1) & (S >= lim[0]) & (S <= lim[1]) & ~((S > G.skip[0]) & (S < G.skip[1])); used = set(); N = None
            if sel.sum() < 2: continue
            for r in C.RATIOS:
                want = G.odo[k] - np.sqrt(a0 * a1) * (r - 1); j = int(np.argmin(abs(G.odo - want)))
                if j == k or j in used or abs(G.odo[j] - want) > .06 * np.sqrt(a0 * a1): continue
                used.add(j); n_, o_ = st(k), st(j); t = time.perf_counter(); H, q = FA.lineup(n_, o_, G.init(k, j), v, G.bands, b, G.search); t1 = time.perf_counter(); sc = None
                if q['ok']:
                    if N is None: N = FA.newpatch(n_, v, z[sel], FA.SLEV[b])
                    sc = FA.score(N, o_, H, FA.SLEV[b])
                out.append(dict(k=k, j=j, b=b, r=r, d=G.odo[k] - G.odo[j], q=q, S=S[sel], z=z[sel], sc=sc, H=H, ta=t1 - t, ts=time.perf_counter() - t1, tp=cache[k][1]))
    return out
if __name__ == '__main__':
    tag, step = sys.argv[1], int(sys.argv[2]); os.makedirs(f'{SC}/{tag}', exist_ok=True)
    with PE(int(os.environ.get('NP', 4))) as ex:
        for n in sys.argv[3:]:
            G = seq(n); ks = [k for k in moving(G, step) if os.path.exists(G.path(k))]; t = time.time(); o = sum(ex.map(job, [(n, ks[i::4]) for i in range(4)]), []); o.sort(key=lambda x: x['k']); pickle.dump(o, open(f"{SC}/{tag}/{n.replace(':', '_')}.pkl", 'wb'))
            ms = lambda q, f: 1e3 * np.median([x[q] for x in o if f(x)] or [0])
            print(n, '%.0f s |' % (time.time() - t), ' | '.join('%d of %d lined up, match %.2f' % (sum(x['q']['ok'] for x in o if x['b'] == b), sum(x['b'] == b for x in o), np.median([x['q']['g'] for x in o if x['b'] == b] or [0])) for b in range(3)), '| ms per pair: line-up', ' '.join('%.1f' % ms('ta', lambda x: x['b'] == b) for b in range(3)), 'score', ' '.join('%.1f' % ms('ts', lambda x: x['b'] == b and x['sc'] is not None) for b in range(3)), 'strip %.1f' % ms('tp', lambda x: True), flush=True)
