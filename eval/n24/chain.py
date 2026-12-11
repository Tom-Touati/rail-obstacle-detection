"""RailGoerl24 has no odometry: neighbour homographies of the ground from features near the track (robust), refined on the track bed; travel from the scale."""
import sys, numpy as np, cv2, json
from data import *
from concurrent.futures import ProcessPoolExecutor as PE
def one(rid):
    G = Goerl(rid); sift = cv2.SIFT_create(2500, contrastThreshold=.02); kd = []; I = [G.get(k) for k in range(G.n)]
    for k in range(G.n):
        v = G.view(k); m = C.band_mask(v, I[k].shape, 0, 3., 30., half=3.2).astype(np.uint8) * 255; kd.append(sift.detectAndCompute(I[k], m))
    Hs = []; q = []
    for k in range(G.n - 1):
        (a, da), (b, db) = kd[k], kd[k + 1]; mt = [p for p, r in (x for x in cv2.BFMatcher().knnMatch(da, db, k=2) if len(x) == 2) if p.distance < .8 * r.distance] if len(a) > 10 and len(b) > 10 else []
        H = None
        if len(mt) >= 12: H, inl = cv2.findHomography(np.float64([a[x.queryIdx].pt for x in mt]), np.float64([b[x.trainIdx].pt for x in mt]), cv2.USAC_MAGSAC, 2., maxIters=5000, confidence=.999)
        n = int(inl.sum()) if H is not None else 0
        Hs.append(H if H is not None else np.eye(3)); q.append(n)
    # travel: where does a point of the centre line 8 m ahead land?  + = older -> newer moves towards the scene
    d = []
    for k in range(G.n - 1):
        v = G.view(k); z = np.array([6., 8., 10., 13.]); u, w = C.ap(Hs[k], v['line'](z), G.vh + G.F / z); z2 = G.F / np.maximum(w - G.vh, 1); d.append(float(np.median(z - z2)))
    odo = np.r_[0, np.cumsum(d)]; np.savez(f'{SC}/chain_{rid}.npz', H=np.array(Hs), odo=odo, q=np.array(q)); return rid, np.array(q), np.array(d)
if __name__ == '__main__':
    with PE(3) as ex:
        for r, q, d in ex.map(one, sys.argv[1:]): print(r, NAMES[r], 'inliers min/med', q.min(), int(np.median(q)), 'travel total %.1f, per step %.1f..%.1f' % (d.sum(), d.min(), d.max()), ' '.join('%.1f' % x for x in np.cumsum(d)[::6]), '| weak steps', [(int(i), int(q[i])) for i in np.where(q < 40)[0]], flush=True)
