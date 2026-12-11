"""N27 picture, step 1 (where the runs are): per case the frame to show.   python eval/n27/grid_data.py <before dir> <after dir> <truth_boxes.json> <out.json> case=scene:echo:rule[:object] ...
rule: drop = largest fall of the echo's confidence, keep = echo highest after, real = middle of the frames where the named object's echo is alarmed after, at 250-600 m, with its body found"""
import json, os, pickle, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'n1')); from credits import owner, SC
A, B, tr, out = sys.argv[1:5]; T = json.load(open(tr)); P = {}; res = []
for c in sys.argv[5:]:
    name, spec = c.split('='); s = spec.split(':'); sc, tid, rule = s[:3]; who = s[3] if len(s) > 3 else None
    for d in (A, B): P.setdefault((d, sc), pickle.load(open(f'{d}/{sc}.pkl', 'rb')))
    R = []
    for f, g in zip(P[A, sc], P[B, sc]):
        a, b = [next((o for o in x['objects'] if o['id'] == tid), None) for x in (f, g)]
        if not a or not b or not a['confirmed']: continue
        z = b['s_obj'] - g['odo_exp']; tb = T[SC.get(sc, sc)][g['index']]; bs = []
        for x in g['bodies']['list']:
            w = owner(dict(u=x['box']['u'], w=x['box']['w'], top=x['box']['v'] - x['box']['h'], v=x['box']['v']), tb) if x['now'] else None
            if who and who.isdigit():       # a body id picked by eye (the ride's hindsight boxes mix up the two persons): its true place = the place of this echo
                if x['now'] and x['id'] == int(who): bs.append((x, dict(name=tid, Z=z)))
            elif w and (who is None or w['name'] == who): bs.append((x, w))
        if bs: R.append((f, g, a, b, z, max(bs, key=lambda q: q[0]['n'])))
    if rule == 'lent':                # frames where the crop credit went to this echo before and not after; the body is the one that gave it
        L = []
        for f, g, a, b, z, _ in R:
            e = a.get('far')
            if not e or e['term'] <= 0 or a['p'] < .3 or b['p'] >= .3: continue
            near = [(abs(x['box']['u'] - e['u']) + abs(x['box']['v'] - e['v']), k, x) for k, x in enumerate(g['bodies']['list']) if x['now'] and x['n'] > 8]
            if not near or min(near)[0] > 15: continue
            x = min(near)[2]; w = owner(dict(u=x['box']['u'], w=x['box']['w'], top=x['box']['v'] - x['box']['h'], v=x['box']['v']), T[SC.get(sc, sc)][g['index']])
            if w: L.append((f, g, a, b, z, (x, w)))
        q = max(L, key=lambda r: r[2]['p'] - r[3]['p'] + .01 * min(r[5][0]['box']['h'], 30)); print(len(L), 'frames')
    elif rule == 'drop': q = max(R, key=lambda r: r[2]['p'] - r[3]['p'] + .002 * min(r[5][0]['n'], 60))
    elif rule == 'keep': q = max(R, key=lambda r: min(r[2]['p'], r[3]['p']) + .002 * min(r[5][0]['n'], 60))
    else: L = [r for r in R if 250 < r[4] < 600 and r[3]['p'] >= .3 and r[5][0]['n'] > 10] or R; q = L[len(L) // 2]
    f, g, a, b, z, (x, w) = q; E = [(o['id'], o['s_obj'] - g['odo_exp'], o['p'], next((v['p'] for v in g['objects'] if v['id'] == o['id']), 0)) for o in f['objects'] if o['confirmed']]
    res.append(dict(case=name, scene=sc, file=g['file'], index=g['index'], echo=tid, z=z, before=a['p'], after=b['p'], hor=g['bodies']['hor'], body=dict(Z=x['s'] - g['odo_exp'], sd=x['sd'], n=x['n'], box={k: float(v) if not isinstance(v, (str, bool)) and v is not None else v for k, v in x['box'].items()}, foot=float(x['foot']), hp=float(x['hp']), who=w['name'], true=w['Z'], fit=x['fit']), echoes=E))
    print(name, {k: res[-1][k] for k in ('index', 'z', 'before', 'after')}, {k: round(v) if isinstance(v, float) else v for k, v in res[-1]['body'].items() if k in ('Z', 'sd', 'n', 'who', 'true')}, [(i, round(z), round(p, 2), round(r, 2)) for i, z, p, r in E])
json.dump(res, open(out, 'w'), default=float)
