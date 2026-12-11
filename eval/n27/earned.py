"""N27, after the frozen score (explains it, decides nothing): alarm seconds of the radar echoes, split by whose body earned them. Credits fade by 0.97 per frame as in the solution;
'own' = at least half of the faded credit came from the body at the echo's own place.   python eval/n27/earned.py <truth_boxes.json> <names comma list> <run dir> ..."""
import json, os, pickle, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'n1')); from credits import owner, SC
T = json.load(open(sys.argv[1])); H = os.path.expanduser('~')
for run in sys.argv[3:]:
    tot = dict(own=0., borrowed=0., false=0.); near = dict(own=0., borrowed=0.); per = {}
    for n in sys.argv[2].split(','):
        k = n.split('+')[0]; tb = T[SC.get(k, k)]; pk = f'{H}/suite/pk/ride' if k == 'ride' else f'{H}/n27/pk/{k}' if k[0] == 'S' else f'{H}/suite/eval/synth/scen{k}'; L = json.load(open(pk + '/labels.json', encoding='utf-8'))['objects']; W = {}
        for f in pickle.load(open(f'{run}/{n}.pkl', 'rb')):
            for o in f['objects']:
                z = o['s_obj'] - f['odo_exp']; w = W.setdefault(o['id'], [0., 0.]); w[0] *= .97; w[1] *= .97; g = min(f['given'], key=lambda g: abs(g[0] - z), default=None); c = []
                if g and g[2] and abs(g[0] - z) < 3: b = max(g[2], key=lambda b: (b[3] >= .5, b[2])); c.append((owner(dict(u=b[0], w=.4 * b[2], top=b[1] - b[2], v=b[1]), tb[f['index']]), 1.))
                e = o.get('far')
                if e and e['term'] > 0: c.append((owner(dict(u=e['u'], w=.35 * e['hp'], top=e['v'] - e['hp'], v=e['v']), tb[f['index']]), 1.))
                for a, q in c: w[0 if a and abs(a['s'] - o['s_obj']) <= max(5, .03 * z) else 1] += q
                if o['confirmed'] and o['p'] >= .3 and o['range'] > 0:
                    l = min(L, key=lambda l: abs(l['s_label_m'] - o['s_obj'])); kind = 'false' if not l['hazard'] else 'own' if w[0] >= w[1] and w[0] > 0 else 'borrowed'; tot[kind] += .2
                    if kind != 'false' and o['range'] <= 200: near[kind] += .2
                    if kind != 'false': per.setdefault(f"{n} {l['name'][:12]}", [0., 0.])[kind == 'borrowed'] += .2
    print(os.path.basename(run), {k: round(v, 1) for k, v in tot.items()}, 'inside 200 m', {k: round(v, 1) for k, v in near.items()}); print('   ', {k: [round(x, 1) for x in v] for k, v in per.items()})
