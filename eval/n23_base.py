"""N23: per-frame base table (INS horizon, band-width horizon, odometer) and image rotation to the k-th previous frame.
    python eval/n23_base.py <package folder with frames, ins.csv, seg cache>"""
import csv, os, sys
from multiprocessing import Pool
import cv2
import numpy as np
from PIL import Image
PKG = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else '.')
HERE = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, os.path.join(HERE, 'solution_v25'))
import align25 as A
import params as P
OUT = os.path.join(HERE, 'eval', 'out', 'n23')
KS = (1, 2, 5, 10)


def frames():
    with open(os.path.join(PKG, 'frames.csv'), newline='') as f:
        return [(int(r['index']), int(r['time_ms']), os.path.join(PKG, r['file'])) for r in csv.DictReader(f)]


FR = frames()
gray = lambda i: cv2.imread(FR[i][2], 0)


def rot_chunk(r):
    cv2.setNumThreads(1)
    past, out = {}, []
    for i in range(r[0] - max(KS), r[1]):
        if i < 0:
            continue
        g = gray(i); past[i] = g
        past.pop(i - max(KS) - 1, None)
        if i < r[0]:
            continue
        pts = A.detect(g); row = []
        for k in KS:
            sol = None
            if i - k in past:
                p, q = A.track(g, past[i - k], pts)
                sol = A.rotation(p, q, A.foe(0.0), iters=120)
            row.append([np.nan] * 5 if sol is None else [*sol[0], sol[1], sol[2].sum()])
        out.append(row)
    return r[0], np.array(out)


def base():
    import inject
    from camera import FrameView
    from tracking import Ego, RadarTracks
    ego = Ego(); radar = RadarTracks(ego); rows = []
    seg = os.path.join(PKG, 'tools', 'rails', 'seg_m2f')
    for t, _, _, kind, m in inject.load_events(PKG):
        if kind == 'ins':
            ego.add(m)
        elif kind == 'radar':
            radar.update(m)
        else:
            te = t - P.FRAME_LATENCY_MS; odo = ego.odo_at(te); pi = ego.pitch_at(te); v = P.V_H + P.PITCH_ROW_A + P.PITCH_ROW_B * pi
            stem = os.path.splitext(os.path.basename(m['file']))[0]
            fv = FrameView(np.array(Image.open(os.path.join(seg, 'labels', stem + '.png'))), np.array(Image.open(os.path.join(seg, 'rail', stem + '.png'))), v)
            e = fv.horizon_from_width()
            busy = any(P.DRIFT_BUSY_M[0] <= o['s_obj'] - odo <= P.DRIFT_BUSY_M[1] for o in radar.objects(t))
            c200 = fv.centre_at(v + P.F_FOOT / 200)[0]
            rows.append([t, odo, v, pi, ego.pitch_at(te, 250), np.nan if e is None else e, busy, ego.spd[-1], np.interp(te, ego.t, ego.alt), c200, fv.top_row])
    return np.array(rows, float)


if __name__ == '__main__':
    sys.path.insert(0, PKG)
    b = base()
    ch = [(a, min(a + 100, len(FR))) for a in range(0, len(FR), 100)]
    with Pool(4) as p:
        R = np.concatenate([x[1] for x in sorted(p.map(rot_chunk, ch), key=lambda x: x[0])])
    np.savez(os.path.join(OUT, 'base.npz'), base=b, cols='t odo v_ins pitch pitch250 band busy spd alt c200 top'.split(), rot=R, ks=KS)
    print(b.shape, R.shape, np.isnan(R[:, :, 0]).sum(0))
