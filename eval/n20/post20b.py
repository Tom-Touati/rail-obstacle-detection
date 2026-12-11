"""N20b, post hoc (not part of the rule): persons with nobody in front of them against persons hidden behind a nearer person. python post20b.py <summary dir> <pk of scenes> <ride pkg> <stress dir>"""
import json, os, sys
from collections import defaultdict
import numpy as np
D, scen, ride, stress = sys.argv[1:]; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); from suite_table import REAL  # noqa: E402
G = defaultdict(lambda: defaultdict(lambda: np.zeros(5)))
for d in sorted(os.listdir(D)):
    s, p = d.split('__', 1); base = p.split('__')[0]; f = f'{D}/{d}/summary.json'
    if not os.path.exists(f) or not all(os.path.exists(f'{D}/{x}__{p}/summary.json') for x in ('v25', 'n9', 'n20')):
        continue
    L = json.load(open((ride if base == 'ride' else f'{scen}/{base}') + '/labels.json', encoding='utf-8'))['objects']; J = json.load(open(f, encoding='utf-8')); real = set() if base == 'ride' else REAL; pos = {o['name']: o['s_label_m'] for o in L if o['hazard'] and o['class'] == 'person' and (o['name'] not in REAL or base == 'ride')}
    for k, o in J['objects'].items():
        if o.get('hazard') and o['class'] == 'person' and k not in real:
            hid = any(0 < o['s_label_m'] - q <= 400 for n, q in pos.items() if n != k); kid = 'child' in k.lower(); b = o['conf>=0.3']['any_class']['coverage_by_band']; g = 'child' if kid else 'behind a nearer person' if hid else 'nobody in front'
            G[g][s] += [b['200-400']['matched'], b['200-400']['n_frames'], b['400-700']['matched'], b['400-700']['n_frames'], 1]
print('| persons | version | 200-400 m | 400-700 m | 200-700 m | cases |\n|---|---|---|---|---|---|')
for g in G:
    for s in ('v25', 'n9', 'n20'):
        a, b, c, d, n = G[g][s]; print(f'| {g} | {s} | {100 * a / max(1, b):.1f} % | {100 * c / max(1, d):.1f} % | {100 * (a + c) / max(1, b + d):.1f} % | {int(n)} |')
