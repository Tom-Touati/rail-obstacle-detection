"""usage: run.py out_tag step seq...   seq = rg<id> | ride | scenX | paste:<name>"""
import sys, time, pickle, numpy as np
from data import *
from concurrent.futures import ProcessPoolExecutor as PE
def seq(n):
    if n.startswith('rg'): return Goerl(n[2:])
    if n.startswith('paste:'): return Ride(n, imgdir=f'{SC}/{n[6:]}/')
    return Ride(n)
def moving(G, step):
    """frames at different places only: a standing train adds no new view"""
    o = []; m = step * (.7 if G.name.startswith('rg') else 1.4)
    for k in range(G.n):
        if not o or min(abs(G.odo[k] - G.odo[i]) for i in o[-40:]) >= m * .95: o.append(k)
    return o
def job(a):
    n, ks = a; G = seq(n); cache = {}; out = []
    def im(k):
        if k not in cache:
            if len(cache) > 60: cache.clear()
            g = G.get(k); cache[k] = (g, C.pyr(cv2.GaussianBlur(g, (0, 0), .6)))
        return cache[k]
    for k in ks:
        v = G.view(k); lim = G.lim; S0 = np.ceil((G.odo[k] + G.lo) / G.ds) * G.ds; S = np.arange(S0, G.odo[k] + G.hi, G.ds); z = S - G.odo[k]
        for b, (a0, a1) in enumerate(G.bands):
            sel = (z >= a0) & (z < a1) & (S >= lim[0]) & (S <= lim[1]) & ~((S > G.skip[0]) & (S < G.skip[1])); used = set()
            if sel.sum() < 2: continue
            for r in C.RATIOS:
                want = G.odo[k] - np.sqrt(a0 * a1) * (r - 1); j = int(np.argmin(abs(G.odo - want)))
                if j == k or j in used or abs(G.odo[j] - want) > .06 * np.sqrt(a0 * a1): continue
                used.add(j); t = time.time(); H, q = C.cascade(im(k)[0], im(j)[0], G.init(k, j), v, G.bands, b, G.search); t1 = time.time()
                sc = np.stack([np.stack(C.score(im(k)[1], im(j)[1], H, v, z[sel], s)) for s in C.SHAPES]) if q['ok'] else None
                out.append(dict(k=k, j=j, b=b, r=r, d=G.odo[k] - G.odo[j], q=q, S=S[sel], z=z[sel], sc=sc, H=H, ta=t1 - t, ts=time.time() - t1))
    return out
if __name__ == '__main__':
    tag, step = sys.argv[1], int(sys.argv[2]); os.makedirs(f'{SC}/{tag}', exist_ok=True)
    with PE(int(os.environ.get('NP', 4))) as ex:
        for n in sys.argv[3:]:
            G = seq(n); ks = [k for k in moving(G, step) if os.path.exists(G.path(k))]; ch = [(n, ks[i::4]) for i in range(4)]; t = time.time(); o = sum(ex.map(job, ch), []); o.sort(key=lambda x: x['k'])
            pickle.dump(o, open(f"{SC}/{tag}/{n.replace(':', '_')}.pkl", 'wb'))
            msg = []
            for b in range(3):
                q = [x for x in o if x['b'] == b]
                if q: msg.append('%s-%s m: %d pairs, lined up %.0f %%, ground match %.2f' % (*G.bands[b], len(q), 100 * np.mean([x['q']['ok'] for x in q]), np.median([x['q']['g'] for x in q])))
            print(n, '%.0f s |' % (time.time() - t), ' | '.join(msg), '| ms align %.0f score %.0f' % (1e3 * np.median([x['ta'] for x in o]), 1e3 * np.median([x['ts'] for x in o if x['sc'] is not None] or [0])), flush=True)
