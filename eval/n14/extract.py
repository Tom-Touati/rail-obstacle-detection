"""N14 step 1: run the unchanged v25 pipeline on a scene with the persons' radar echoes removed and store, per frame, what
CameraOnly.update receives (free person blobs, odometer, confirmed radar positions, horizon), plus where each pasted person truly is.
    python eval/n14/extract.py <main folder> <out dir> scenB scenF scenG        (reads the main folder only)
The far crop is off: it only changes radar objects, not the camera-only path."""
import csv, json, os, pickle, sys
sys.dont_write_bytecode = True
MAIN, OUT, SCENES = os.path.abspath(sys.argv[1]), sys.argv[2], sys.argv[3:]
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
DROP = {'scenA': (11, 12), 'scenB': (14,), 'scenE': (27,), 'scenF': (41, 42), 'scenG': (31, 33, 34), 'scenJ': ()}    # radar tracks on persons
seg_dir = lambda s: next(d for d in (os.path.join(MAIN, 'eval', 'synth', s, 'seg'), os.path.join(MAIN, 'runs', 'error_explorer', 'seg', s)) if os.path.isdir(d))


def persons(scene):
    T = json.load(open(os.path.join(MAIN, 'eval', 'synth', scene, 'truth.json'), encoding='utf-8'))['objects']
    return [dict(name=o['name'], s=o['s'], lat=o.get('lat', 0.), H=1.75 * o.get('scale', 1.), keep_top=o.get('keep_top', 1.)) for o in T if o.get('kind', 'person_a') in ('person_a', 'person_b')]


def target(b, true):
    """name of the pasted person a blob lies on (by image position, not by distance)"""
    best = None
    for n, p in true.items():
        x = abs(b['u'] - p['u']) / max(3., .5 * p['hp']); lo, hi = max(b['top'], p['v'] - p['hp']), min(b['v'], p['v'])
        if x < 1 and hi - lo > .5 * min(b['h'], p['hp']) and (best is None or abs(b['h'] - p['hp']) < best[0]):
            best = (abs(b['h'] - p['hp']), n)
    return best[1] if best else None


def main():
    os.environ.update(PERCEPTION_DEV='1', V25_CROP='0', V25_STACK='0'); sys.path[:0] = [os.path.join(ROOT, 'solution_v25'), MAIN, os.path.join(MAIN, 'eval')]
    import numpy as np, inject, inject_synth as IS, label_crops as LC, confidence as C, camera
    for sc in SCENES:
        P_ = persons(sc); seg = camera.CachedSegmenter(seg_dir(sc)); camera.make_segmenter = lambda: seg
        import perception as PE
        PE.make_segmenter = lambda: seg; p = PE.Perception(); rec = []; keep = C.CameraOnly.update
        def spy(self, blobs, odo_exp, odo_now, radar_s):
            rows = keep(self, blobs, odo_exp, odo_now, radar_s); rec.append(dict(blobs=[dict(b) for b in blobs], odo_exp=odo_exp, odo_now=odo_now, radar_s=list(radar_s), rows=rows)); return rows
        p.cam_only.update = spy.__get__(p.cam_only)
        for t, _, _, kind, m in inject.load_events(os.path.join(MAIN, 'eval', 'synth', sc)):
            if kind == 'ins': p.on_ins(m)
            elif kind == 'radar': p.on_radar(dict(m, detections=[d for d in m['detections'] if d['track_id'] not in DROP[sc]]))
            else:
                n = len(rec); p.on_frame(dict(index=m['index'], time_ms=t, image=None))
                if len(rec) == n: continue
                r = rec[-1]; r.update(index=m['index'], t=t, v_h=p.debug[-1]['v_h'], file=m['file']); now = LC.ride.at(t)['odo']; true = {}
                for o in P_:
                    q = IS.place(m['index'], o['s'], o['lat'])
                    if q: true[o['name']] = dict(q, hp=IS.F * o['H'] / q['Z'], range=o['s'] - now, H=o['H'], keep_top=o['keep_top'])
                r['true'] = true
                for b in r['blobs']: b['target'] = target(b, true)
        pickle.dump(rec, open(os.path.join(OUT, sc + '.pkl'), 'wb')); print(sc, len(rec), 'frames', sum(bool(r['rows']) for r in rec), 'with camera-only rows', flush=True)


main()
