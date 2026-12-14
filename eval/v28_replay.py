"""CPU replay of a solution folder on one package with v25's stored far-crop maps (no network run). Development only.
    python eval/v28_replay.py <solution dir> <package dir> <out prefix> --maps <crop_cache .npz> --rot <dir> [--pixels <dir>] [--mapped S,S] [--end-ms T]
The whole solution runs, with two stored inputs: the person map of every crop (key: frame time, radar track; v25's own GPU run) and the camera rotation between frames
(made here on the first run, then reused). --pixels: maps stored under the SHA-1 of the crop pixels (switch cases of experiment N1), --mapped: pretend that a mapped
structure stands at these places. Writes <out>.csv (as inject.py) and <out>.debug.json. eval/v28_run.py compares v25's replay with v25's real run."""
import argparse, csv, hashlib, json, os, pickle, sys
import cv2
import numpy as np
ap = argparse.ArgumentParser(); ap.add_argument('sol'); ap.add_argument('pkg'); ap.add_argument('out'); ap.add_argument('--maps'); ap.add_argument('--rot', required=True); ap.add_argument('--pixels'); ap.add_argument('--gone', default='')
ap.add_argument('--mapped'); ap.add_argument('--end-ms', type=int); a = ap.parse_args()
os.environ.update(PERCEPTION_DEV='1', PERCEPTION_SEG='cache:' + os.path.join(a.pkg, 'seg'), V25_CROP='1', V25_STACK='1'); cv2.setNumThreads(1)
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..')); sys.path[:0] = [os.path.abspath(a.sol), ROOT]
import params as P, crop25, perception   # noqa: E402
import align25 as A25                     # noqa: E402
import inject                             # noqa: E402
name = os.path.basename(os.path.normpath(a.pkg)); rf = os.path.join(a.rot, name + '.pkl'); ROT = pickle.load(open(rf, 'rb')) if os.path.exists(rf) else None; new = {}
gone = {int(x) for x in a.gone.split(',') if x}; cur = dict(t=0, tids=[]); count = dict(stored=0, pixels=0)
Z = np.load(a.maps); MAP = Z['map']; KEY = {(int(t), int(k)): i for i, (t, k) in enumerate(zip(Z['time_ms'], Z['track'])) if int(k) not in gone}


class Net:
    def __init__(self, seg):
        pass

    def __call__(self, crops):
        out = []
        for c, k in zip(crops, cur['tids']):
            i = KEY.get((cur['t'], k))
            if i is None:                                    # raises if it is not stored: nothing is guessed
                out.append(np.load(os.path.join(a.pixels, hashlib.sha1(c.tobytes()).hexdigest() + '.npy')).astype(np.float32)); count['pixels'] += 1
            else:
                out.append(MAP[i].astype(np.float32)); count['stored'] += 1
        return out


call, rotation = crop25.FarCrop.__call__, A25.rotation


def wrapped(self, image, view, objs, odo, t_exp, *x):
    cur['t'] = int(t_exp) + P.FRAME_LATENCY_MS; cur['tids'] = [o['tid'] for o in sorted((o for o in objs if o['confirmed'] and crop25.Z_MIN <= o['z_cam'] <= crop25.Z_MAX), key=lambda o: o['z_cam'])[:crop25.MAX_TRACKS]]
    return call(self, image, view, objs, odo, t_exp, *x)


def rot(p, q, e, *x, **k):
    if ROT is not None:
        return ROT[cur['t']]
    new[cur['t']] = r = rotation(p, q, e, *x, **k); new[cur['t']] = r = None if r is None else (r[0], r[1], None); return r


crop25.CropNet, crop25.FarCrop.__call__, A25.rotation = Net, wrapped, rot
if ROT is not None:
    A25.detect, A25.track = (lambda g, *x: None), (lambda *x: (None, None))
p = perception.Perception()
if a.mapped is not None:
    p.infra.ahead = lambda *x: [dict(s=float(s)) for s in a.mapped.split(',') if s]
blank, rows, n = np.zeros((720, 1280, 3), np.uint8), [], 0
for t, _, _, kind, msg in inject.load_events(a.pkg):
    if a.end_ms and t > a.end_ms:
        break
    if kind == 'ins': p.on_ins(msg)
    elif kind == 'radar': p.on_radar(msg)
    else:
        img = cv2.imread(msg['file'] if os.path.exists(msg['file']) else os.path.join(a.pkg, msg['file'])) if ROT is None or a.pixels else blank
        for r in p.on_frame(dict(index=msg['index'], time_ms=msg['time_ms'], image=img)):
            rows.append(dict(r, time_ms=msg['time_ms']))
        n += 1
if ROT is None and not a.end_ms:
    os.makedirs(a.rot, exist_ok=True); pickle.dump(new, open(rf + f'.{os.getpid()}', 'wb')); os.replace(rf + f'.{os.getpid()}', rf)
F = ['time_ms', 'object_id', 'class', 'range_m', 'lateral_m', 'confidence', 'sources']; os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
with open(a.out + '.csv', 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, F, lineterminator='\n', restval=''); w.writeheader(); w.writerows(rows)


def clean(o):                                              # as eval/run_debug.py
    if isinstance(o, dict): return {k: clean(v) for k, v in o.items() if k != 'track'}
    if isinstance(o, (list, tuple)): return [clean(v) for v in o]
    if isinstance(o, (float, np.floating)): return round(float(o), 3)
    return int(o) if isinstance(o, np.integer) else o


json.dump(clean(p.debug), open(a.out + '.debug.json', 'w', encoding='utf-8')); print(name, n, 'frames', len(rows), 'rows', count)
