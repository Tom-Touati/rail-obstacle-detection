"""time per frame as it would run live on one core: strip for every frame; every STEP metres of travel a new set of 9 pairs, at most CAP pairs per frame. usage: live.py [cap] [step m] [ridegeo.npz frames-folder]"""
import sys, os, time
import numpy as np, cv2, core as C, fast as FA
def main(cap=3, step=5.6, frames=range(0, 600)):
    if len(sys.argv) > 4: from ridegeo import Ride; G = Ride(sys.argv[3], sys.argv[4])
    else: from data import Ride; G = Ride('rideall')
    st = {}; todo = []; last = -1e9; T = []; np_ = 0; ok = 0; tl = ts = 0.; N = {}
    for k in [q for q in frames if os.path.exists(G.path(q))]:
        im = cv2.imread(G.path(k)); t0 = time.perf_counter(); v = G.view(k); st[k] = FA.Strip(im, v, 28, 272)
        if G.odo[k] - last >= step and not todo:
            last = G.odo[k]; S = np.arange(np.ceil((G.odo[k] + 32) / 2) * 2, G.odo[k] + 170, 2.); z = S - G.odo[k]; N = {}
            for r in C.RATIOS:
                for b, (a0, a1) in enumerate(G.bands):
                    want = G.odo[k] - np.sqrt(a0 * a1) * (r - 1); c = [i for i in st if abs(G.odo[i] - want) < 3 and i < k]
                    if c: todo.append((k, min(c, key=lambda i: abs(G.odo[i] - want)), b, z[(z >= a0) & (z < a1)]))
        for _ in range(min(cap, len(todo))):
            q, j, b, z = todo.pop(0); vv = G.view(q); t1 = time.perf_counter(); H, i = FA.lineup(st[q], st[j], G.init(q, j), vv, G.bands, b, G.search); t2 = time.perf_counter(); np_ += 1; ok += i['ok']
            if i['ok']:
                if b not in N: N[b] = FA.newpatch(st[q], vv, z, FA.SLEV[b])
                FA.score(N[b], st[j], H, FA.SLEV[b])
            tl += t2 - t1; ts += time.perf_counter() - t2
        T.append(1e3 * (time.perf_counter() - t0))
        for i in [i for i in st if G.odo[i] < G.odo[k] - 95]: del st[i]
    T = np.array(T); print('cap %d, every %.1f m: ms per frame mean %.1f median %.1f p95 %.1f max %.1f | pairs %d (%.2f per frame), lined up %.0f %%, line-up %.1f ms, score %.1f ms per pair' % (cap, step, T.mean(), np.median(T), np.percentile(T, 95), T.max(), np_, np_ / len(T), 100 * ok / np_, 1e3 * tl / np_, 1e3 * ts / np_))
if __name__ == '__main__': main(*(int(sys.argv[1]), float(sys.argv[2])) if len(sys.argv) > 2 else ())
