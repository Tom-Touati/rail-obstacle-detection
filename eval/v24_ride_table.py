"""Ride criteria R1-R5 of eval/out/v24_prereg.md for several own_eval tags (eval/out/<tag>/summary.json) against v16.
    python eval/v24_ride_table.py v16 stab stack ..."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from blob_study_score import ride_metrics
PKG = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
tags = sys.argv[1:]
M = {t: ride_metrics(json.load(open(os.path.join(PKG, 'eval', 'out', t, 'summary.json'), encoding='utf-8'))) for t in tags}
b = M[tags[0]]
print('tag | R1 FA frames | wrong person | far alarm | near alarm | far label | near label | cov(near/far/tripod 0-100,100-200,200-400) min diff | verdict')
for t in tags:
    m = M[t]; ok = []
    ok.append(m['fa_frames'] <= b['fa_frames']); ok.append(m['wrong_person'] <= b['wrong_person'])
    for k in ('person_far', 'person_near'):
        ok.append(m[k]['alarm'] >= b[k]['alarm'] - 25); ok.append(m[k]['label'] >= b[k]['label'] - 25)
    dmin = 9
    for k in ('person_near', 'person_far', 'tripod'):
        for bd in ('0-100', '100-200', '200-400'):
            x, y = b[k]['cov'][bd], m[k]['cov'][bd]
            if x is None: continue
            d = (y if y is not None else -1) - x; dmin = min(dmin, d); ok.append(d >= -0.05)
    print(f"{t:8s}| {m['fa_frames']} (s {m['fa_s']}) | {m['wrong_person']} | {m['person_far']['alarm']} | {m['person_near']['alarm']} | {m['person_far']['label']} | {m['person_near']['label']} | {dmin:+.3f} | {'PASS' if all(ok) else 'FAIL'}"
          f" | first det any-conf far/near {m['person_far']['det_any_conf']}/{m['person_near']['det_any_conf']} cov400-700 near {m['person_near']['cov']['400-700']} far {m['person_far']['cov']['400-700']}")
