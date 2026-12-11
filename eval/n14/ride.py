"""N14, ride, REPORT ONLY (chose nothing): all radar echoes removed, so the two persons can only be seen by the camera. Reference = their
radar positions (eval/labels/objects.json, s_radar_m), independent of the foot rows.   python eval/n14/ride.py <main folder> <out pickle>"""
import json, os, pickle, sys
sys.dont_write_bytecode = True
MAIN, OUT = os.path.abspath(sys.argv[1]), sys.argv[2]; HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
os.environ.update(PERCEPTION_DEV='1', V25_CROP='0', V25_STACK='0'); sys.path[:0] = [os.path.join(ROOT, 'solution_v25'), MAIN, os.path.join(MAIN, 'eval'), HERE]
import numpy as np, inject, label_crops as LC, camera, perception as PE, variants as X
X.F = 10994.; seg = camera.CachedSegmenter(os.path.join(MAIN, 'tools', 'rails', 'seg_m2f')); PE.make_segmenter = lambda: seg; p = PE.Perception(); rec = []
keep = p.cam_only.update
p.cam_only.update = lambda b, e, n, s: (rec.append(dict(blobs=[dict(x, target=None) for x in b], odo_exp=e, odo_now=n, radar_s=list(s))), keep(b, e, n, s))[1]
S = {o['name']: o['s_radar_m'] for o in json.load(open(os.path.join(MAIN, 'eval', 'labels', 'objects.json'), encoding='utf-8'))['objects'] if o['class'] == 'person'}
for t, _, _, kind, m in inject.load_events(MAIN):
    if kind == 'ins': p.on_ins(m)
    elif kind == 'frame':
        n = len(rec); p.on_frame(dict(index=m['index'], time_ms=t, image=None))
        if len(rec) > n: now = LC.ride.at(t)['odo']; rec[-1].update(index=m['index'], t=t, v_h=p.debug[-1]['v_h'], file=m['file'], true={k: dict(range=s - now) for k, s in S.items()})
for r in rec:                       # whose blob: the near person stands right, the far one left (columns read from the pictures); a merged blob has the near one's feet
    if 'index' not in r: continue
    for b in r['blobs']: b['target'] = 'person_near' if b['u'] >= (661 if r['index'] < 530 else 667) or b['w'] * r['true']['person_near']['range'] / 4655 > 1.1 else 'person_far'
rec = [r for r in rec if 'index' in r]; pickle.dump(rec, open(OUT, 'wb'))
for F in (10994., 10572.):
    X.F = F
    for nm in sys.argv[3:] or ('median', 'p10', 'final'):
        q = np.array([(z, e - z) for _, _, t, z, e in X.replay(rec, X.V[nm]) if t]); print(f'foot plane {F:.0f} {nm:7s} rows {len(q)}', ' | '.join(f"{lo}-{hi} m n{m.sum()} outside {100*np.mean(abs(q[m,1])>np.maximum(5,.03*q[m,0])):.0f}% error {np.median(q[m,1]):+.1f} [{np.percentile(q[m,1],10):+.0f},{np.percentile(q[m,1],90):+.0f}]" for lo, hi in ((0, 60), (60, 100), (100, 200), (200, 400)) for m in [(q[:, 0] >= lo) & (q[:, 0] < hi)] if m.any()), f'| all outside {100*np.mean(abs(q[:,1])>np.maximum(5,.03*q[:,0])):.0f}% median {np.median(q[:,1]):+.1f}')
