"""N23: run solution_n23/horizon23.py causally over the ride (frames, odometer, INS pitch / altitude, rail band centre) -> horizon per frame and distance.
    python eval/n23_run.py <package> <tag> ['{"level_n": 100}'] [first] [last]"""
import json, os, sys, time
import cv2, numpy as np
HERE = os.path.abspath(os.path.join(os.path.dirname(__file__), '..')); OUT = os.path.join(HERE, 'eval', 'out', 'n23')
args = sys.argv[1:]; sys.argv = ['x', args[0]]; sys.path.insert(0, os.path.join(HERE, 'eval'))
from n23_base import FR
sys.path.insert(0, os.path.join(HERE, 'solution_n23'))
import horizon23 as H, params as P
cv2.setNumThreads(1)
ZQ = [100., 130., 170., 220., 290., 400., 50., 60., 80., 550., 700.]


def run(cfg, a=0, e=10 ** 9, drift=0.0, images=True):
    b = np.load(os.path.join(OUT, 'base.npz'))['base']; C = np.load(os.path.join(OUT, 'band.npz'))['C']; odo = np.maximum.accumulate(b[:, 1]); h = H.Horizon(cfg); out = np.full((len(b), len(ZQ)), np.nan); lev = np.full((len(b), 3), np.nan); t0 = time.time()
    for i in range(a, min(e, len(b))):
        h.update(cv2.imread(FR[i][2], 0), odo[i], b[i, 2], H.centre_line(C[i])); h.th += drift
        out[i] = [h.horizon_at(z) for z in ZQ]; lev[i] = h.level, h.th, h.n_meas
    return out, lev, (time.time() - t0) / max(1, min(e, len(b)) - a)


if __name__ == '__main__':
    cfg = json.loads(args[2]) if len(args) > 2 else {}; dr = cfg.pop('drift', 0.0)
    o, l, s = run(cfg, int(args[3]) if len(args) > 3 else 0, int(args[4]) if len(args) > 4 else 10 ** 9, dr)
    np.savez(os.path.join(OUT, f'run_{args[1]}.npz'), H=o, Z=ZQ, lev=l); print(args[1], f'{1000 * s:.0f} ms per frame, measurements {l[-1 if np.isfinite(l[-1, 2]) else np.where(np.isfinite(l[:, 2]))[0][-1], 2]:.0f}')
