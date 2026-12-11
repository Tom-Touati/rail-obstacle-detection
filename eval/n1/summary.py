"""N1 / N9 summary over several runs.   python eval/n1/summary.py <run dir v25> <run dir> ...
False alarm = a row with confidence >= 0.3 that lies on no true object (eval/own_eval.py gate max(5 m, 3 %)), seconds of frames. Steady alarm = 4 of 5 frames."""
import json, os, sys
import numpy as np
R = [a for a in sys.argv[1:] if a[0] != "-"]; PK = json.load(open(R[0] + '/packages.json')); nm = [os.path.basename(r) for r in R]; tot, true = {}, {}


def one(run, name, pk):
    rec = json.load(open(f'{run}/{name}.json')); L = json.load(open(pk + '/labels.json', encoding='utf-8'))['objects']; dt = (rec[-1]['time_ms'] - rec[0]['time_ms']) / 1000 / (len(rec) - 1)
    fa = {}; hit = {l['name']: [] for l in L if l['hazard']}; wrong = anyfa = 0
    for q in rec:
        T = [(l, l['s_label_m'] - q['odo']) for l in L]; f = False; seen = set()
        for r in q['rows']:
            m = [(abs(r['range_m'] - z), l) for l, z in T if z > 0 and abs(r['range_m'] - z) <= max(5, .03 * z)]; l = min(m, key=lambda x: x[0])[1] if m else None
            if r['confidence'] < .3: continue
            if l is None or not l['hazard']: n = l['name'] if l else 'nothing'; fa[n] = fa.get(n, 0) + dt; f = True
            else: seen.add(l['name'])
            wrong += r['class'] == 'person' and (l is None or l['class'] != 'person')
        anyfa += f * dt
        for l, z in T:
            if l['hazard'] and z > 0: hit[l['name']].append((z, l['name'] in seen))
    st = {}
    for n, h in hit.items():
        a = [x[1] for x in h]; k = next((k for k in range(len(a) - 4) if sum(a[k:k + 5]) >= 4), None); st[n] = (round(h[k][0]) if k is not None else None, sum(a) * dt, sum(y for z, y in h if z <= 200) * dt)
    return anyfa, fa, wrong, st, {l['name']: l for l in L}


for name, (pk, half) in PK.items():
    if not all(os.path.exists(f'{r}/{name}.json') for r in R): continue
    X = [one(r, name, pk) for r in R]; t = tot.setdefault(half, np.zeros((5, len(R))))
    for j, x in enumerate(X):
        t[:, j] += (x[0], x[1].get('turnout_2', 0), x[1].get('echo', 0) + x[1].get('phantom', 0), x[2], sum(v[1] for v in x[3].values()))
    print(f'{half:7}{name:5} false s', ' '.join('%6.1f' % x[0] for x in X), '| switch 2', ' '.join('%5.1f' % x[1].get('turnout_2', 0) for x in X), '| echo', ' '.join('%5.1f' % (x[1].get('echo', 0) + x[1].get('phantom', 0)) for x in X), '| wrong person rows', ' '.join('%4d' % x[2] for x in X))
    for n in X[0][3]:
        s = [x[3][n] for x in X]
        if any(abs(v[1] - s[0][1]) > 1 or v[0] != s[0][0] for v in s) or '-v' in sys.argv: print('        %-20s first steady m %s | alarm s %s | within 200 m %s' % (n[:20], ' '.join('%4s' % (v[0] or '-') for v in s), ' '.join('%5.1f' % v[1] for v in s), ' '.join('%5.1f' % v[2] for v in s)))
print('\nTOTAL', nm)
for h, t in tot.items():
    for k, w in enumerate(('false-alarm s', 'on switch 2 s', 'on echo/phantom s', 'wrong person rows', 'true objects, alarm s')): print(f'{h:7} {w:24}', ' '.join('%8.1f' % x for x in t[k]))
