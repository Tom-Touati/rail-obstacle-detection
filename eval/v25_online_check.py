"""Code check, not a score: the crop evidence computed by solution_v25 online equals the offline e:3 score on the report-only ride windows.
    python eval/v25_online_check.py <package> far_set.pkl scores.json"""
import csv, json, os, pickle, sys
import cv2
import numpy as np
os.environ.update(V25_CROP='1', V25_STACK='1', PERCEPTION_DEV='1')
PKG = os.path.abspath(os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.join(PKG, 'solution_v25'))
from perception import Perception  # noqa: E402

pk = sys.argv[1]; W = pickle.load(open(sys.argv[2], 'rb')); S = json.load(open(sys.argv[3]))['e:3|0']; want = {}
for w, s in zip(W, S):
    if w['kind'] in ('person_near', 'person_far') and 200 <= w['Z'] <= 700:
        want.setdefault(int(w['name'].split('@')[1]), []).append((w['kind'], w['Z'], s))
ev = [(int(r['time_ms']), 0, r) for r in csv.DictReader(open(pk + '/ins.csv'))] + [(int(r['time_ms']), 1, r) for r in json.load(open(pk + '/radar.json'))] + [(int(r['time_ms']), 2, r) for r in csv.DictReader(open(pk + '/frames.csv'))]
ev.sort(key=lambda e: e[:2]); P = Perception(); need = {i - k for i in want for k in range(3)}; a, b = [], []
for t, k, r in ev:
    if k == 0:
        P.on_ins({x: (y if x == 'fix_quality' else float(y)) for x, y in r.items()})
    elif k == 1:
        P.on_radar(r)
    elif int(r['index']) in need:
        i = int(r['index']); P.on_frame(dict(index=i, time_ms=t, image=cv2.imread(os.path.join(pk, r['file']))))
        for kind, Z, s in want.get(i, []):
            o = min(P.debug[-1]['objects'], key=lambda o: abs(o['range'] - Z)); f = o.get('far')
            print(i, kind, f'{Z:.0f} m offline {s:.4f}', 'online', None if not f else (round(f['score'], 4), f['n'], round(f['term'], 2)), f"track range {o['range']:.0f}")
            if f:
                a.append(s); b.append(f['score'])
print('correlation', np.corrcoef(a, b)[0, 1], 'median |difference|', np.median(np.abs(np.array(a) - b)))
