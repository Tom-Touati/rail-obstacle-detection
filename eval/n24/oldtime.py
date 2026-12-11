"""old version on the same machine, per 9-pair set as the test used it and per pair. usage: oldtime.py ridegeo.npz frames"""
import sys, os, time, numpy as np, cv2, core as C
from ridegeo import Ride
G = Ride(sys.argv[1], sys.argv[2]); C.SHAPES[:] = C.SHAPES[:7]; T = []
for k in range(170, 290, 12):
    v = G.view(k); a = cv2.imread(G.path(k), 0); p = C.pyr(cv2.GaussianBlur(a, (0, 0), .6)); z = np.arange(32, 170, 2.)
    for b, (a0, a1) in enumerate(G.bands):
        j = int(np.argmin(abs(G.odo - (G.odo[k] - np.sqrt(a0 * a1) * .3)))); o = cv2.imread(G.path(j), 0); P = C.pyr(cv2.GaussianBlur(o, (0, 0), .6)); t = time.perf_counter(); H, q = C.align(a, o, G.init(k, j), v, a0 * .9, a1 * 1.15, G.search); s = (z >= a0) & (z < a1)
        for h in C.SHAPES: C.score(p, P, H, v, z[s], h)
        T.append(1e3 * (time.perf_counter() - t))
print('old version: %.0f ms per pair (median), %.0f ms per frame with three pairs' % (np.median(T), 3 * np.mean(T)))
