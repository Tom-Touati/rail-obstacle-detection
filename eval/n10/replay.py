"""N10: replay the confidence step of solution_n10 on the stored per-frame inputs (eval/n10/run_pkg.py with v25) and score it by eval/out/n10_plan.md.
    python eval/n10/replay.py <base dir> DEV|CHECK|RIDE  name1='{"switches": "CARRY,EYE", "memory": 10}' ...      (v25 is always the first column)"""
import glob, json, os, pickle, re, sys
import numpy as np
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')); sys.path.insert(0, os.path.join(ROOT, 'solution_n10'))
import params as P  # noqa: E402
import carry10, confidence, crop25  # noqa: E402
from camera import FrameView  # noqa: E402
from confidence import ObjectBelief  # noqa: E402

PERSON = dict(A={11: 600., 12: 820.}, B={14: 780.}, E={27: 640.}, F={41: 766.9, 42: 593.5}, G={31: 560., 33: 710., 34: 820.}, I={56: 800.})
OTHER = dict(C={21: 560., 22: 760.}, D={24: 600., 25: 720.}, E={28: 840.}, F={43: 479., 44: 677.9}, G={32: 572.}, H={51: 560., 52: 680., 53: 800.}, I={54: 560., 55: 680.})
FALSE = dict(A={13: 700.}, C={23: 660.}, D={26: 520.})
SPLIT = dict(DEV='AFCH', CHECK='BEGDI'); TH = .3; TABLE = dict(carry10.T)


def replay(R, cfg):
    """[{tid: (p, class)}] per frame. cfg None = v25 as it ran"""
    if cfg is None:
        return [{int(o['id'][1:]): (o['p'] if o['confirmed'] else 0., o['cls']) for o in f['objects']} for f in R]
    sw = cfg.get('switches', 'CARRY').split(','); confidence.WIDTH_OFF_PX = 20.0 if 'WIDTH' in sw else 0.0; carry10.CARRY, carry10.EYE, own = 'CARRY' in sw, 'EYE' in sw, 'OWNER' in sw; carry10.ALARM, carry10.MAP = 'ALARM' in sw, 'MAP' in sw; plain = 'PLAIN' in sw; mapped = cfg.get('mapped'); fit = carry10.Fit(); carry10.T.clear(); carry10.T.update(TABLE); carry10.T.update({k: v for k, v in cfg.items() if k not in ('switches', 'mapped')}); B, out = {}, []
    for f in R:
        row = {}; E = {t: dict(e, one=f['one'][t], denied=False, rank=e['misfit']) for t, e in f['raw'].items()}
        for t in sorted(E, key=lambda t: f['z'][t]) if own else []:
            E[t]['rank'] = fit.rank(t, E[t]['one'], f['geo'][t], E[t]['hp'], FrameView.row_tol(f['z'][t]))
        if E: crop25.FarCrop.exclusive(crop25.FarCrop, E, f['persons'])
        for o in f['objects']:
            t = int(o['id'][1:]); b = B.setdefault(t, ObjectBelief(o['id'])); fc = E.get(t)
            b.update_radar(o); b.update_camera(o['cues'], f['z'].get(t, o['range'])); known = o['known_infra'] if mapped is None else any(abs(o['s_obj'] - m) <= max(P.INFRA_GATE_M, .03 * max(o['range'], 0.)) for m in mapped)
            if plain:                                       # v25's own rule, so that a map can be invented for it too
                p = b.probability()
                if fc is not None and fc['term'] > 0 and not (o['cues'] is not None and o['cues']['person'] > 0): p = 1 / (1 + np.exp(-(np.log(p / (1 - p)) + fc['term']))); b.person_lo = min(6., b.person_lo + fc['term'] / 3)
            else: p = carry10.update(b, fc, o['cues'], f['z'].get(t, o['range']))
            if known and carry10.map_applies(b, o['cues'], fc): p = 1 / (1 + np.exp(-(np.log(p / (1 - p)) - P.INFRA_LLR)))
            elif o['confirmed']: p = max(p, P.RADAR_FLOOR_P)
            p = carry10.hold(b, p); p = carry10.alarm(b, p)
            row[t] = (p if o['confirmed'] else 0., b.cls(p))
        out.append(row)
    return out


def steady(on):
    return next((k + next(j for j in range(5) if on[k + j]) for k in range(len(on) - 4) if sum(on[k:k + 5]) >= 4), None)


def track(R, X, tid, s):
    """frames of one true echo from 700 m to 100 m: (range, alarm on)"""
    return [(s - f['odo'], x.get(tid, (0,))[0] >= .3) for f, x in zip(R, X) if 100 <= s - f['odo'] <= 700]


def true_score(R, X, tid, s):
    q = track(R, X, tid, s); k = steady([a for _, a in q])
    lab = next((s - f['odo'] for f, x in zip(R, X) if x.get(tid, (0, ''))[1] == 'person' and x[tid][0] >= .3 and s - f['odo'] <= 700), 0.)
    return dict(label=lab, steady=np.mean([a for _, a in q[k:]]) if k is not None else 0., first=q[k][0] if k is not None else 0., whole=np.mean([a for _, a in q]), far=np.mean([a for r, a in q if r >= 400] or [np.nan]), offs=sum(x and not y for (_, x), (_, y) in zip(q[k:], q[k + 1:])) if k is not None else 0)


def false_frames(R, X, tid, s):
    """seconds with a false alarm on this echo, outside the frames where a ride person is in its row gate or no crop map exists"""
    n = m = w = 0
    for f, x in zip(R, X):
        z = s - f['odo']
        if z <= 0 or tid not in x: continue
        if (200 <= z <= 700 and tid in f.get('lost', [])) or any(h - f['odo'] < 800 and abs(P.F_FOOT / (h - f['odo']) - P.F_FOOT / z) <= FrameView.row_tol(z) for h in (1142.3, 1167.2)): continue
        n += 1; m += x[tid][0] >= TH; w += x[tid][0] >= .15 and x[tid][1] == 'person'
    return m * .2, n * .2, w


def score(D, split, cfg, want=None):
    T, O, F = [], [], []
    for f in sorted(D):
        n = os.path.basename(f)[:-4]; sc = n[4]
        if sc not in SPLIT[split]: continue
        R = D[f]; X = replay(R, cfg); virt = '@' in n
        if not virt:
            T += [dict(true_score(R, X, t, s), name=f'{n}:{t}') for t, s in PERSON.get(sc, {}).items()]; O += [dict(true_score(R, X, t, s), name=f'{n}:{t}') for t, s in OTHER.get(sc, {}).items()]
        for t, s in (list(enumerate(map(float, n.split('@')[1].split('+')), 90)) if virt else FALSE.get(sc, {}).items()):
            a, b, w = false_frames(R, X, t, s); F.append(dict(fa=a, t=b, wrong=w, name=f'{n}:{t}', kind=('front' if sc in 'AF' else 'empty track') if virt else 'labelled'))
    return T, O, F


def line(name, T, O, F):
    m = lambda L, k: 100 * np.mean([x[k] for x in L]) if L else float('nan'); fa = lambda k: sum(x['fa'] for x in F if x['kind'] == k)
    cl = [x for x in T if '__' not in x['name']]
    return f"| {name} | {m(T, 'steady'):.1f} | {m(cl, 'steady'):.1f} | {np.mean([x['first'] for x in T]):.0f} | {m(T, 'whole'):.1f} | {100 * np.nanmean([x['far'] for x in T]):.1f} | {np.mean([x['offs'] for x in T]):.1f} | {fa('labelled') + fa('empty track'):.1f} ({fa('labelled'):.1f} + {fa('empty track'):.1f}) of {sum(x['t'] for x in F if x['kind'] != 'front'):.0f}; {fa('front'):.1f} of {sum(x['t'] for x in F if x['kind'] == 'front'):.0f} | {m(O, 'whole'):.1f} / {m(O, 'steady'):.1f} | {sum(x['wrong'] for x in F if x['kind'] != 'front')} / {sum(x['wrong'] for x in F if x['kind'] == 'front')} |"


HEAD = '| version | steadiness % (first steady alarm to 100 m) | clean scenes only | first steady alarm m | alarm share 700-100 m % | 400-700 m % | switch-offs per approach | false-alarm s (labelled + empty track) of s; echo in front of a person | other obstacles: share 700-100 / steadiness % | rows called person on false echoes (counted / in front) |\n|' + '---|' * 10
if __name__ == '__main__':
    base, split = sys.argv[1:3]; D = {f: pickle.load(open(f, 'rb')) for f in glob.glob(base + '/scen*.pkl') if os.path.basename(f)[4] in SPLIT[split]}
    cfgs = [('v25', None)] + [(a.split('=', 1)[0], json.loads(a.split('=', 1)[1])) for a in sys.argv[3:]]; res = {n: score(D, split, c) for n, c in cfgs}
    print(split, len(D), 'runs;', len(res['v25'][0]), 'person approaches,', len(res['v25'][1]), 'other obstacles,', len(res['v25'][2]), 'false echoes\n'); print(HEAD)
    for n, r in res.items(): print(line(n, *r))
    if os.environ.get('EACH'):
        for k in range(3):
            for i, x in enumerate(res['v25'][k]): print(x['name'], ' | '.join(' '.join(f'{a}={v:.2f}' for a, v in res[n][k][i].items() if not isinstance(v, str)) for n in res))
