"""N27 score from the .csv files of eval/n27/run_all.py.   python eval/n27/score.py <names comma list> <run dir> <run dir> ... [-v]
A row counts as alarm from confidence 0.3. It lies on a true object when it is within max(5 m, 3 %) of one (gate of eval/own_eval.py).
false echo = alarm rows on an empty echo (switch 1 / 2, phantom, added echo; seconds of rows); elsewhere = alarm rows on neither; steady alarm = 4 of 5 frames."""
import collections, csv, json, os, sys
import numpy as np
H = os.path.expanduser('~'); V = '-v' in sys.argv; a = [x for x in sys.argv[1:] if x[0] != '-']; names, runs = a[0].split(','), a[1:]


def one(run, n):
    k = n.split('+')[0]; pk = f'{H}/suite/pk/ride' if k == 'ride' else f'{H}/n27/pk/{k}' if k[0] == 'S' else f'{H}/suite/eval/synth/scen{k}'
    L = json.load(open(pk + '/labels.json', encoding='utf-8'))['objects']; odo = ODO(pk); R = collections.defaultdict(list)
    for r in csv.DictReader(open(f'{run}/{n}.csv')): R[int(r['time_ms'])].append(r)
    T = [int(r['time_ms']) for r in csv.DictReader(open(pk + '/frames.csv'))]; dt = (T[-1] - T[0]) / 1000 / (len(T) - 1); fa, hit, wrong, caut = collections.Counter(), {l['name']: [] for l in L if l['hazard']}, 0, 0
    for t in T:
        o = odo(t); P = [(l, l['s_label_m'] - o) for l in L]; seen = set()
        for r in R[t]:
            g, c = float(r['range_m']), float(r['confidence']); m = [(abs(g - z), l) for l, z in P if z > 0 and abs(g - z) <= max(5, .03 * z)]; tr = [x for x in m if x[1]['hazard']]; l = min(tr or m, key=lambda x: x[0])[1] if m else None
            if c < .3: caut += r['object_id'][0] == 'b'; continue
            if l is None or not l['hazard']: fa[('cam:' if r['object_id'][0] in 'bc' else '') + (l['name'] if l else 'elsewhere')] += dt
            else: seen.add(l['name'])
            wrong += r['class'] == 'person' and (l is None or l['class'] != 'person')
        for l, z in P:
            if l['hazard'] and z > 0: hit[l['name']].append((z, l['name'] in seen))
    S = {}
    for nm, h in hit.items():
        x = [b for _, b in h]; k = next((k for k in range(len(x) - 4) if sum(x[k:k + 5]) >= 4), None); far = [b for z, b in h if 400 <= z <= 700]; S[nm] = (round(h[k][0]) if k is not None else 0, sum(x) * dt, sum(b for z, b in h if z <= 200) * dt, 100 * np.mean(far) if far else np.nan)
    return fa, S, wrong, caut, {l['name']: l for l in L}


_o = {}
def ODO(pk):
    if pk not in _o:
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'solution_n27')); from tracking import Ego; e = Ego()
        for r in csv.DictReader(open(pk + '/ins.csv')): e.add(r)
        _o[pk] = e.odo_at
    return _o[pk]


f1 = lambda v: ' '.join('%7.1f' % x for x in v); ech = lambda fa: sum(v for k, v in fa.items() if 'elsewhere' not in k and 'cam:' not in k)
tot = []
for n in names:
    X = [one(r, n) for r in runs]; tot.append([[ech(x[0]), x[0]['turnout_2'], sum(v for k, v in x[0].items() if k in ('phantom', 'echo')), x[0]['elsewhere'], sum(v for k, v in x[0].items() if 'cam:' in k), sum(v[1] for v in x[1].values()), sum(v[2] for v in x[1].values()), x[2], x[3] / 5, sum(x[4][m]['class'] == 'person' and x[1][m][0] < X[0][1][m][0] - 50 for m in x[1])] for x in X])
    if V:
        print('==', n, '| false echo s', f1(ech(x[0]) for x in X), '| switch 2', f1(x[0]['turnout_2'] for x in X), '| wrong person rows', f1(x[2] for x in X))
        for m in X[0][1]: print(f'   {m[:20]:20} steady m ' + ' '.join('%4d' % x[1][m][0] for x in X), '| alarm s', f1(x[1][m][1] for x in X), '| <200 m', f1(x[1][m][2] for x in X), '| 400-700 %', f1(x[1][m][3] for x in X))
t = np.array(tot).sum(0); print(f"{'TOTAL ' + ','.join(names):44}", ' '.join('%7s' % os.path.basename(r)[:7] for r in runs))
for j, w in enumerate(('false-alarm s on empty echoes', '  of these switch 2', '  of these phantom / added echo', 'radar alarm s at no object', 'camera-own alarm s at no true object', 'alarm s on true hazards', '  of these inside 200 m', 'wrong person rows', 'camera-own caution, s of rows', 'persons with first steady alarm > 50 m later')): print(f'{w:44}', f1(t[:, j]))
