"""N10: one package through a solution folder on the CPU with cached crop maps; keeps the per-frame fusion inputs.
    python eval/n10/run_pkg.py <solution_dir> <package_dir> <crop cache .npz> <out prefix> [reference v25 csv]
Writes <out prefix>.csv (rows as inject.py writes them) and <out prefix>.pkl (per frame: objects, cues, far evidence)."""
import csv, json, os, pickle, sys, time
import cv2
import numpy as np
sol, pkg, cache, out = sys.argv[1:5]; ref = sys.argv[5] if len(sys.argv) > 5 else None
os.environ.setdefault('V25_CROP', '1'); os.environ.setdefault('V25_STACK', '1'); os.environ.update(PERCEPTION_DEV='1', PERCEPTION_SEG='cache:' + os.path.join(pkg, 'seg'))
cv2.setNumThreads(1); sys.path.insert(0, os.path.abspath(sol)); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import params as P, crop25, cachenet  # noqa: E402
cachenet.install(crop25, P, cache)
from perception import Perception  # noqa: E402

RAD = json.load(open(pkg + '/radar.json'))
if os.environ.get('N10_VIRTUAL'):                             # invented echoes: scene A's phantom track (no body there) moved to other places, ids 90+
    A = {r['time_ms']: [d for d in r['detections'] if d['track_id'] == 13] for r in json.load(open(os.environ['N10_PHANTOM']))}
    for r in RAD:
        r['detections'] = [d for d in r['detections'] if str(d['track_id']) not in os.environ.get('N10_DROP', '').split(',')]
        for i, s in enumerate(map(float, os.environ['N10_VIRTUAL'].split(','))):
            r['detections'] += [dict(d, track_id=90 + i, range_m=round(d['range_m'] + s - 700, 2)) for d in A.get(r['time_ms'], []) if 0 < d['range_m'] + s - 700 < 790]
ev = [(int(r['time_ms']), 0, r) for r in csv.DictReader(open(pkg + '/ins.csv'))] + [(int(r['time_ms']), 1, r) for r in RAD] + [(int(r['time_ms']), 2, r) for r in csv.DictReader(open(pkg + '/frames.csv'))]
ev.sort(key=lambda e: e[:2]); p = Perception(); rec, rows = [], []; T0 = time.time(); snap = {}
call = crop25.FarCrop.__call__; excl = crop25.FarCrop.exclusive


def body_height(m, x, y, hp):
    """height (source px) of the body in the map: rows around (x, y) whose mean over the body width stays above half of its maximum (as in N1 / N9)"""
    w = max(1, int(round(.35 * hp))) // 2; p = m[:, max(0, x - w):x + w + 1].mean(1); lo, hi = max(0, int(y - 2 * hp)), min(96, int(y + .5 * hp) + 1); r = lo + int(np.argmax(p[lo:hi])); t = .5 * p[r]; a = b = r
    while a > 0 and p[a - 1] >= t: a -= 1
    while b < 95 and p[b + 1] >= t: b += 1
    return float(b - a + 1)


def keep(self, o, persons):
    snap['raw'] = {k: dict(v) for k, v in o.items()}; snap['persons'] = {k: [dict(u=b['u'], v=b['v'], h=b['h']) for b in v] for k, v in persons.items()}
    cur = self.past[-1]; one, geo = {}, {}
    for tid in o:                                             # newest crop alone, for evidence that is accumulated here
        f, m = cur['maps'][tid]; g = crop25.gate(snap['z'][tid], snap['tol']); b = crop25.boxmean(m, o[tid]['hp'])[g]; one[tid] = float(b.max())
        y, x = np.unravel_index(int(np.argmax(b)), b.shape); y += g[0].start; x += g[1].start; geo[tid] = (int(y) - crop25.FY, int(x) - crop25.FX, body_height(m, x, y, o[tid]['hp']))
    snap['one'] = one; snap['geo'] = geo; return excl(self, o, persons)


def call2(self, image, view, objs, odo, t_exp, persons):
    snap.clear(); snap['z'] = {o['tid']: o['z_cam'] for o in objs}; snap['tol'] = view.row_tol; return call(self, image, view, objs, odo, t_exp, persons)


crop25.FarCrop.exclusive, crop25.FarCrop.__call__ = keep, call2
F = ['time_ms', 'object_id', 'class', 'range_m', 'lateral_m', 'confidence', 'sources']
for t, k, r in ev:
    if k == 0: p.on_ins({x: (y if x == 'fix_quality' else int(y) if x == 'time_ms' else float(y)) for x, y in r.items()})
    elif k == 1: p.on_radar(r)
    else:
        rr = p.on_frame(dict(index=int(r['index']), time_ms=t, image=cv2.imread(os.path.join(pkg, r['file']))))
        rows += [dict({f: '' for f in F}, time_ms=t, **x) for x in rr]
        if p.debug and p.debug[-1]['time_ms'] == t:
            rec.append(dict(p.debug[-1], raw=snap.get('raw', {}), persons=snap.get('persons', {}), one=snap.get('one', {}), geo=snap.get('geo', {}), z=snap.get('z', {}), rows=rr, lost=[k[1] for k in cachenet.CacheNet.lost if k[0] == t]))
with open(out + '.csv', 'w', newline='') as f:
    w = csv.DictWriter(f, F, lineterminator='\n'); w.writeheader(); w.writerows(rows)
pickle.dump(rec, open(out + '.pkl', 'wb')); C = cachenet.CacheNet
msg = f'{os.path.basename(out)}: {len(rec)} frames, {len(rows)} rows, crops found {C.hit} cut {C.cut} missing {C.miss}, {time.time() - T0:.0f} s'
if ref and os.path.exists(ref) and not os.environ.get('N10_VIRTUAL'):
    g = lambda r: (r['time_ms'], r['object_id'], r['class'], round(float(r['range_m']), 1), round(float(r['confidence']), 2)); a = [g(x) for x in csv.DictReader(open(ref))]; b = [g(dict(x, time_ms=str(x['time_ms']))) for x in rows]
    msg += f'; against the stored v25 rows: {len(a)} rows, {sum(x != y for x, y in zip(a, b)) + abs(len(a) - len(b))} differ'
print(msg, flush=True)
