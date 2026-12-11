"""N27: one package through a solution folder on the CPU with v25's cached crop maps. Development only (cached segmentation, cached crops).
    python eval/n27/run_pkg.py <solution_dir> <package_dir> <crop cache .npz> <out prefix> [reference v25 csv]
Writes <out prefix>.csv (rows as inject.py writes them) and .pkl (per frame: rows, objects, blobs, who got which blob, far evidence, bodies).
A missing crop map (an added echo) is cut from the stored map of the echo with the nearest foot row, as in N10.
N27_MAP=<s1,s2> adds mapped structures at these places (switches with a map entry)."""
import csv, json, os, pickle, sys, time
import cv2
import numpy as np
sol, pkg, cache, out = sys.argv[1:5]; ref = sys.argv[5] if len(sys.argv) > 5 else None
os.environ.setdefault('V25_CROP', '1'); os.environ.setdefault('V25_STACK', '1'); os.environ.update(PERCEPTION_DEV='1', PERCEPTION_SEG='cache:' + os.path.join(pkg, 'seg'))
cv2.setNumThreads(1); sys.path.insert(0, os.path.abspath(sol))
import params as P, crop25, perception  # noqa: E402


class Net:
    table, foot, keys, feet, n = {}, {}, [], [], [0, 0, 0]

    def __init__(self, seg): pass

    def __call__(self, crops):
        o = []
        for k, (u, v) in zip(self.keys, self.feet):
            e = None if k[1] in GONE else Net.table.get(k); Net.n[0 if e is not None else 1] += 1
            if e is None:
                c = sorted((abs(v - b), v - b, u - a, t) for a, b, t in Net.foot.get(k[0], []) if abs(v - b) <= 20 and abs(u - a) < 20)
                if c:
                    _, dv, du, t = c[0]; e = cv2.warpAffine(Net.table[(k[0], t)], np.array([[1, 0, -du], [0, 1, -dv]], float), (96, 96), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
                else:
                    Net.n[2] += 1; e = np.zeros((96, 96), np.float32)
            o.append(e)
        return o


GONE = {70, 71}; z = np.load(cache); m = z['map'].astype(np.float32)
for i, (a, b) in enumerate(zip(z['time_ms'], z['track'])): Net.foot.setdefault(int(a), []).append((float(z['foot_u'][i]), float(z['foot_v'][i]), int(b))); Net.table[(int(a), int(b))] = m[i]
crop25.CropNet = Net; call = crop25.FarCrop.__call__


def wrapped(self, image, view, objs, odo, t_exp, *a, **kw):
    near = sorted((o for o in objs if o['confirmed'] and crop25.Z_MIN <= o['z_cam'] <= crop25.Z_MAX), key=lambda o: o['z_cam'])[:crop25.MAX_TRACKS]
    Net.keys = [(int(t_exp + P.FRAME_LATENCY_MS), int(o['tid'])) for o in near]; Net.feet = [(view.centre_at(view.row_of(o['z_cam']))[0], view.row_of(o['z_cam'])) for o in near]
    snap['view'] = view; snap['persons'] = a[0]; r = call(self, image, view, objs, odo, t_exp, *a, **kw); snap['maps'] = {k: (f, m.astype(np.float16)) for k, (f, m) in self.past[-1]['maps'].items()} if near else {}; return r


crop25.FarCrop.__call__ = wrapped; snap = {}
given = []; cues0 = perception.FrameView.cues
def cues(self, Z, assigned=None): given.append((Z, [c['k'] for c in assigned or []], [(c['u'], c['v'], c['h'], c['person_frac']) for c in assigned or []])); return cues0(self, Z, assigned)
perception.FrameView.cues = cues
if os.environ.get('N27_MAP'):
    import osm_map; a0 = osm_map.InfraMap.ahead; extra = [float(x) for x in os.environ['N27_MAP'].split(',')]
    osm_map.InfraMap.ahead = lambda self, lat, lon, odo: a0(self, lat, lon, odo) + [dict(s=s, name='test') for s in extra]
ev = [(int(r['time_ms']), 0, r) for r in csv.DictReader(open(pkg + '/ins.csv'))] + [(int(r['time_ms']), 1, r) for r in json.load(open(pkg + '/radar.json'))] + [(int(r['time_ms']), 2, r) for r in csv.DictReader(open(pkg + '/frames.csv'))]
ev.sort(key=lambda e: e[:2]); p = perception.Perception(); rec, rows = [], []; T0 = time.time()
for t, k, r in ev:
    if k == 0: p.on_ins({x: (y if x == 'fix_quality' else int(y) if x == 'time_ms' else float(y)) for x, y in r.items()})
    elif k == 1: p.on_radar(r)
    else:
        snap.clear(); given.clear(); rr = p.on_frame(dict(index=int(r['index']), time_ms=t, image=cv2.imread(os.path.join(pkg, r['file'])))); rows += [dict(time_ms=t, **x) for x in rr]
        if p.debug and p.debug[-1]['time_ms'] == t: rec.append(dict(p.debug[-1], rows=rr, odo_exp=p.ego.odo_at(t - P.FRAME_LATENCY_MS), file=r['file'], comps=[dict(c) for c in snap['view']._components()] if 'view' in snap else [], given=list(given), maps=snap.get('maps', {}) if os.environ.get('N27_MAPS') else {}))
F = ['time_ms', 'object_id', 'class', 'range_m', 'lateral_m', 'confidence', 'sources']
with open(out + '.csv', 'w', newline='') as f: w = csv.DictWriter(f, F, lineterminator='\n'); w.writeheader(); w.writerows(rows)
pickle.dump(rec, open(out + '.pkl', 'wb')); msg = f'{os.path.basename(out)}: {len(rec)} frames, {len(rows)} rows, crops found/cut/empty {Net.n[0]}/{Net.n[1] - Net.n[2]}/{Net.n[2]}, {time.time() - T0:.0f} s'
if ref and os.path.exists(ref):
    g = lambda r: (str(r['time_ms']), r['object_id'], r['class'], round(float(r['range_m']), 2), round(float(r['confidence']), 3)); a = [g(x) for x in csv.DictReader(open(ref))]; b = [g(x) for x in rows]
    msg += f'; stored rows {len(a)}, {sum(x != y for x, y in zip(a, b)) + abs(len(a) - len(b))} differ'
print(msg, flush=True)
