"""N10: crop cache for packages that v25 never ran on (real network, unchanged weights, on the CPU): scenes B and J with invented radar echoes on the pasted persons.
Same file format as eval/v25_logged_perception.py.   N10_MODEL=<dir> python eval/n10/make_crops.py <package> <s1,s2,...> <phantom radar.json> <out.npz>"""
import csv, json, os, sys, time
import cv2
import numpy as np
pkg, places, phantom, out = sys.argv[1:5]; ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')); os.environ.update(V25_CROP='1', V25_STACK='1', PERCEPTION_DEV='1', PERCEPTION_SEG='cache:' + pkg + '/seg'); sys.path.insert(0, ROOT + '/solution_v25')
import torch  # noqa: E402
torch.set_num_threads(int(os.environ.get('OMP_NUM_THREADS', 2))); cv2.setNumThreads(1)
import camera, crop25, params as P  # noqa: E402
camera.MODEL = os.environ['N10_MODEL']; ROWS, call, T0 = [], crop25.FarCrop.__call__, time.time()


def logged(self, image, view, objs, odo, t_exp, persons):
    r = call(self, image, view, objs, odo, t_exp, persons); z = {o['tid']: o['z_cam'] for o in objs}
    for t, e in r.items():
        f, m = self.past[-1]['maps'][t]; ROWS.append((t_exp + P.FRAME_LATENCY_MS, t, z[t], f[0], f[1], e['score'], e['n'], e['term'], e['u'], e['v'], e['misfit'], m.astype(np.float16)))
    return r


crop25.FarCrop.__call__ = logged; crop25.STACK = False                    # the single crops are all that is stored; stacking is redone in the replay
from perception import Perception  # noqa: E402
RAD = json.load(open(pkg + '/radar.json')); A = {r['time_ms']: [d for d in r['detections'] if d['track_id'] == 13] for r in json.load(open(phantom))}
for r in RAD:
    for i, s in enumerate(map(float, places.split(','))): r['detections'] += [dict(d, track_id=90 + i, range_m=round(d['range_m'] + s - 700, 2)) for d in A.get(r['time_ms'], []) if 0 < d['range_m'] + s - 700 < 790]
ev = [(int(r['time_ms']), 0, r) for r in csv.DictReader(open(pkg + '/ins.csv'))] + [(int(r['time_ms']), 1, r) for r in RAD] + [(int(r['time_ms']), 2, r) for r in csv.DictReader(open(pkg + '/frames.csv'))]
ev.sort(key=lambda e: e[:2]); p = Perception(); n = 0
for t, k, r in ev:
    if k == 0: p.on_ins({x: (y if x == 'fix_quality' else float(y)) for x, y in r.items()})
    elif k == 1: p.on_radar(r)
    else:
        p.on_frame(dict(index=int(r['index']), time_ms=t, image=cv2.imread(os.path.join(pkg, r['file'])))); n += 1
        if n % 50 == 0: print(n, 'frames', len(ROWS), 'crops', round(time.time() - T0), 's', flush=True)
K = ('time_ms', 'track', 'z_cam', 'foot_u', 'foot_v', 'score', 'n', 'term', 'peak_u', 'peak_v', 'misfit', 'map'); np.savez_compressed(out, **{a: np.array([r[i] for r in ROWS]) for i, a in enumerate(K)}); print('done', len(ROWS))
