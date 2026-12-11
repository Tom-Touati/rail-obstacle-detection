"""N20b: one package through solution_n20 on the CPU, both networks from their stores. python run20.py <solution> <package> <crop cache dir> <n20 cache dir> <out dir> name=switches ...
switches: '-' = N9 only, 'avg' = the average, 'v25' = N9 off too. Each version writes <out>/<name>__<package>.csv."""
import csv, json, os, sys, time
import cv2
import numpy as np
sol, pkg, cc, nc, out = sys.argv[1:6]; name = os.path.basename(os.path.normpath(pkg)); os.environ.update(V25_CROP='1', V25_STACK='1', N1_SHADOW='0', N9_SIZE='1', N20_AVG='0', PERCEPTION_DEV='1', PERCEPTION_SEG='cache:' + os.path.join(pkg, 'seg')); cv2.setNumThreads(1); sys.path[:0] = [os.path.abspath(sol), os.path.dirname(os.path.abspath(__file__))]
import params as P, align25 as A25, crop25, shadow, tiny20, cachenet  # noqa: E402
cachenet.install(crop25, P, os.path.join(cc, name + '.npz')); z = np.load(os.path.join(nc, name + '.npz')); TAB = {(int(a), int(b)): m.astype(np.float32) for a, b, m in zip(z['time_ms'], z['track'], z['map'])}; MISS = [0]


class TinyCache:
    def __call__(self, image, feet, hps):
        k = cachenet.CacheNet.keys; MISS[0] += sum(x not in TAB for x in k); return [TAB.get(x, np.full((28, 28), -9, np.float32)) for x in k]


# the alignment does not depend on the version: computed once per frame
for fn in ('detect', 'track'):
    f0 = getattr(A25, fn); mem = {}

    def f(*a, f0=f0, mem=mem):
        k = tuple((x.shape, hash(x[::7].tobytes())) for x in a if x is not None)
        if k not in mem:
            mem[k] = f0(*a)
        return mem[k]
    setattr(A25, fn, f)
from perception import Perception  # noqa: E402
# the frame's own view (segmentation, track band, blobs) does not depend on the version either: kept for the current frame only
import camera  # noqa: E402
NOW, KEEP = [None], {}


def once(cls, fn, get, put):
    f0 = getattr(cls, fn)

    def f(self, *a):
        k = (fn, NOW[0], getattr(self, 'v_h', None) if fn == '_components' else None)
        if fn == '_components' and hasattr(self, '_comps'):
            return self._comps
        if k not in KEEP:
            KEEP[k] = get(self, f0(self, *a)); return f0(self, *a) if fn == '_components' else put(self, KEEP[k])
        return put(self, KEEP[k])
    setattr(cls, fn, f)


def put_comps(v, c):
    v._comps = [dict(x) for x in c]; return v._comps


def put_band(v, b):
    v.centre, v.width, v.corridor_px = (x.copy() for x in b)


once(camera.CachedSegmenter, '__call__', lambda s, r: r, lambda s, r: (r[0].copy(), r[1].copy())); once(camera.FrameView, '_follow_track', lambda v, r: (v.centre.copy(), v.width.copy(), v.corridor_px.copy()), put_band); once(camera.FrameView, '_components', lambda v, r: [dict(x) for x in r], put_comps)
F = ['time_ms', 'object_id', 'class', 'range_m', 'lateral_m', 'confidence', 'sources']; ev = [(int(r['time_ms']), 0, r) for r in csv.DictReader(open(pkg + '/ins.csv'))] + [(int(r['time_ms']), 1, r) for r in json.load(open(pkg + '/radar.json'))] + [(int(r['time_ms']), 2, r) for r in csv.DictReader(open(pkg + '/frames.csv'))]; ev.sort(key=lambda e: e[:2]); V = [a.split('=') for a in sys.argv[6:]]; PS, R = [], [[] for _ in V]; T0 = time.time()


def setv(s):
    shadow.N9 = crop25.N9 = s != 'v25'; tiny20.ON = s == 'avg'


tiny20.Tiny = TinyCache
for _, s in V:
    setv(s); PS.append(Perception())
for t, k, r in ev:
    r = {x: (y if x == 'fix_quality' else int(y) if x == 'time_ms' else float(y)) for x, y in r.items()} if k == 0 else r
    fr = dict(index=int(r['index']), time_ms=t, image=cv2.imread(os.path.join(pkg, r['file']))) if k == 2 else None
    NOW[0] = t; KEEP.clear() if k == 2 else None
    for (_, s), p, rows in zip(V, PS, R):
        setv(s)
        if k < 2:
            (p.on_radar if k else p.on_ins)(r)
        else:
            rows += [dict({f: '' for f in F}, time_ms=t, **x) for x in p.on_frame(fr)]; p.debug.clear() if hasattr(p, 'debug') else None
for (n, _), rows in zip(V, R):
    with open(f'{out}/{n}__{name}.csv', 'w', newline='') as f:
        w = csv.DictWriter(f, F, lineterminator='\n'); w.writeheader(); w.writerows(rows)
print(name, [len(x) for x in R], 'crop maps missing', cachenet.CacheNet.miss, 'network maps missing', MISS[0], round(time.time() - T0), 's', flush=True)
