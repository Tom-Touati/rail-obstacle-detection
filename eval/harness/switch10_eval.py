"""Step 10: the multi-crop switch recogniser with accumulation (variants/switch10.py, whole-frame masks only) against switch_labels.json.
    HARNESS_SET=real python switch10_eval.py DEV|HELD [OUT.json]        (only the recordings of that split are played; HELD once, at the end)
Scored as switch_eval.py scores the skeleton detector: per picture the recogniser 'fires' when a switch cell (counted in NEED pictures) is seen in
this picture; picture-level recall and precision; for the ride also the distance at which each labelled zone is first recognised (3 pictures in a row)."""
import sys
from multiprocessing import Pool

import run as R
from run import *

L = load(os.path.join(HERE, 'switch_labels.json')); SPLIT = sys.argv[1]


def one(name):
    R.VAR.masks = 'own' if name == 'ride' else None                  # the ride: the adopted form's own whole-frame masks; RailGoerl24: the package's stored whole-frame masks
    pk = pkg(name); R.play(name, 0, len(pk['frames']), 0); return name, [list(x[:3]) for x in R.VAR.sw10s['log']]


def label(name, i, odo):
    t = L[name]
    if 'zones' in t:
        a, b = t['view_m']; hit = [k for s, e, k in t['zones'] if s <= odo + b and e >= odo + a]
        return hit[0] if hit else t['else']
    return next(k for s, e, k in t['frames'] if s <= i <= e)


if __name__ == '__main__':
    names = [n for n in L if n != 'note' and L[n]['split'] == SPLIT]
    with Pool(min(8, len(names)), init, ('v29_s10m',)) as p: logs = dict(p.map(one, names, chunksize=1))
    out = {}; S = {}
    for name, log in logs.items():
        sp = L[name]['split'] + ('_ride' if name == 'ride' else ''); c = S.setdefault(sp, dict(tp=0, fn=0, fp=0, tn=0, fp_where={}))
        for i, odo, places in log:
            lab = label(name, i, odo); fire = bool(places) if 'zones' not in L[name] else any(L[name]['view_m'][0] <= s - odo <= L[name]['view_m'][1] for s in places)
            sw = lab in ('switch', 'crossover'); c['tp' if sw and fire else 'fn' if sw else 'fp' if fire else 'tn'] += 1
            if fire and not sw: c['fp_where'].setdefault(f'{name}:{lab}', []).append(i)
        if 'zones' in L[name]:
            for s0, e0, k in L[name]['zones']:
                run_, first = 0, None
                for i, odo, places in log:
                    ok = any(s0 - 10 <= s <= e0 + 10 for s in places); run_ = run_ + 1 if ok else 0
                    if run_ >= 3 and first is None: first = (i, round(s0 - odo, 1))
                out[f'ride zone {s0}-{e0} {k}'] = dict(first_picture=first and first[0], distance_to_start_m=first and first[1])
    for sp, c in S.items():
        rec = c['tp'] / max(1, c['tp'] + c['fn']); pre = c['tp'] / max(1, c['tp'] + c['fp'])
        out[sp] = dict(c, recall=round(rec, 2), precision=round(pre, 2), fp_where={k: [v[0], v[-1], len(v)] for k, v in c['fp_where'].items()}); print(sp, out[sp])
    for k, v in out.items():
        if k.startswith('ride zone'): print(k, v)
    from variants import switch10 as W
    save(sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, 'out', f'switch10_eval_{SPLIT}.json'), dict(out, settings=dict(KV=W.KV, WIDE=W.WIDE, GROW=W.GROW, FRAC=W.FRAC, NEED=W.NEED)), indent=0)
