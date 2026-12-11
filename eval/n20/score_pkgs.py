"""N20b: the network's maps at exactly the places of v25's stored crops, one npz per package, for CPU replays. python score_pkgs.py <solution_n20> <crop_cache dir> <out dir> <package>...
Keys: time_ms, track, z_cam, foot_u, foot_v (copied from the crop cache), map (28 x 28 person log-odds, float16), z, du, dv (highest value in v25's gate and its place from the foot point, source px)."""
import csv, os, sys
from concurrent.futures import ThreadPoolExecutor
import cv2
import numpy as np
sol, cache, out = sys.argv[1:4]; sys.path.insert(0, sol); cv2.setNumThreads(1)
import params as P, tiny20  # noqa: E402
from camera import FrameView  # noqa: E402
T = tiny20.Tiny(); HK = P.F_PX * P.PERSON_H_M; os.makedirs(out, exist_ok=True)
for p in sys.argv[4:]:
    n = os.path.basename(os.path.normpath(p)); f = os.path.join(out, n + '.npz')
    if os.path.exists(f):
        continue
    c = np.load(os.path.join(cache, n + '.npz')); t, tr, Z, u, v = (c[k] for k in ('time_ms', 'track', 'z_cam', 'foot_u', 'foot_v')); fr = {int(r['time_ms']): os.path.join(p, r['file']) for r in csv.DictReader(open(p + '/frames.csv'))}; M = np.zeros((len(t), 28, 28), np.float16); q = np.zeros((len(t), 3), np.float32); ts = np.unique(t)
    with ThreadPoolExecutor(3) as ex:
        for k in range(0, len(ts), 64):
            for a, im in zip(ts[k:k + 64], ex.map(lambda x: cv2.imread(fr[int(x)]), ts[k:k + 64])):
                i = np.where(t == a)[0]; m = T(im, list(zip(u[i], v[i])), list(HK / Z[i]))
                for j, x in zip(i, m):
                    M[j] = x; q[j] = tiny20.peak(x, HK / Z[j], FrameView.row_tol(Z[j]), P.CORRIDOR_HALF_M * P.F_PX / Z[j])
    np.savez_compressed(f, time_ms=t, track=tr, z_cam=Z, foot_u=u, foot_v=v, map=M, z=q[:, 0], du=q[:, 1], dv=q[:, 2]); print(n, len(t), flush=True)
