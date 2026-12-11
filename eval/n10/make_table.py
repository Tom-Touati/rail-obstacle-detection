"""N10: solution_n10/far10.json from the DEV half of v25's FAR windows (eval/n10/outside.py output; no ride persons, no scenes).
    python eval/n10/make_table.py outside.json <far_llr.json of experiment N6>"""
import json, math, os, sys
import numpy as np
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')); W = [w for w in json.load(open(sys.argv[1])) if w['split'] == 'dev']
E, T = [.003, .01, .03, .1, .3], [13, 18, 24]; h = lambda q: np.bincount(np.searchsorted(E, np.concatenate([w['s'] for w in q])), minlength=6) / 10.0      # in windows: 10 frames of a window are one look
tier = lambda w: sum(w['hp'] >= e for e in T); cl = h([w for w in W if w['kind'] == 'clear']) + .5; cl /= cl.sum(); ob = h([w for w in W if w['kind'] == 'object']) + .5; ob /= ob.sum(); L, F = [], []
for t in range(4):
    q = [w for w in W if w['kind'] == 'person' and tier(w) == t]; p = h(q) + .5; p /= p.sum(); v = np.log((.5 * p + .5 * ob) / cl); v = np.maximum.accumulate(v); L.append([round(float(min(3., max(-3., x))), 2) for x in v])
    d = (sum(w['whole'] for w in q) + .5) / (len(q) + 1); F.append(round(math.log(1 - d), 2)); print(t, len(q), 'person', p.round(3), 'llr', L[-1], 'whole frame sees', round(d, 2))
print('clear', cl.round(4), 'object', ob.round(3))
N6 = {a: {b: {x: c[b][x] for x in ('ln_score', 'llr')} for b in ('near', 'far')} for a, c in json.load(open(sys.argv[2], encoding='utf-8'))['curves'].items()}
json.dump(dict(source='eval/n10/make_table.py, DEV half of the FAR windows of v25 (video persons, cut-out persons, drawn pole and drum, clear places); n6 = eval/n6/far_llr.json of branch exp/n6-n7-far-crop (DEV half)', curve='steps', cap=2.0, v25_yes=2.0, v25_no=0.0, v25_threshold=0.002118772827088833, score_edges=E, hp_edges=T, llr=L, blind_floor=F, blind_max_hp=53, memory=15, idle_memory=10, gain=1.0, hold_off=0.0, denied='fade', owner='nearfit', size_bias=-0.15, size_ok=0.4, size_weight=2.0, fit_memory=25, fit_score=0.01, n6=N6),
          open(os.path.join(ROOT, 'solution_n10', 'far10.json'), 'w', newline='\n'), indent=1)
