"""How well does the skeleton fork detector (variants/forks.py) recognise switches?   HARNESS_SET=real python switch_eval.py [VARIANT]
Truth: switch_labels.json (by eye). Per picture the detector 'fires' when a fork place seen in this picture has 3 votes. Picture-level recall and
precision per split; the ride's switch zones also give the distance at which each is first recognised (3 pictures in a row) and where it fires
wrongly. -> out/switch_eval.json"""
import sys
from multiprocessing import Pool

import run as R
from run import *

L = load(os.path.join(HERE, 'switch_labels.json')); NAME = sys.argv[1] if len(sys.argv) > 1 else 'v29_s2'


def one(name):
    pk = pkg(name); R.play(name, 0, len(pk['frames']), 0); log = R.VAR.fork_log; R.VAR.fork_log = []; return name, log


def label(name, i, odo):
    t = L[name]
    if 'zones' in t:
        a, b = t['view_m']; hit = [k for s, e, k in t['zones'] if s <= odo + b and e >= odo + a]
        return hit[0] if hit else t['else']
    return next(k for s, e, k in t['frames'] if s <= i <= e)


if __name__ == '__main__':
    with Pool(8, init, (NAME,)) as p: logs = dict(p.map(one, [n for n in L if n != 'note'], chunksize=1))
    out = {}; S = {}
    for name, log in logs.items():
        sp = L[name]['split'] + ('_ride' if name == 'ride' else ''); c = S.setdefault(sp, dict(tp=0, fn=0, fp=0, tn=0, fp_where={}))
        for i, odo, places in log:
            lab = label(name, i, odo); fire = bool(places) if 'zones' not in L[name] else any(L[name]['view_m'][0] <= s - odo <= L[name]['view_m'][1] for s in places)
            sw = lab in ('switch', 'crossover')
            c['tp' if sw and fire else 'fn' if sw else 'fp' if fire else 'tn'] += 1
            if fire and not sw: c['fp_where'].setdefault(f'{name}:{lab}', []).append(i)
        if 'zones' in L[name]:                                                        # first recognition distance of the ride's switches
            for s0, e0, k in L[name]['zones']:
                run_, first = 0, None
                for i, odo, places in log:
                    ok = any(s0 - 10 <= s <= e0 + 10 for s in places); run_ = run_ + 1 if ok else 0
                    if run_ >= 3 and first is None: first = (i, round(s0 - odo, 1))
                out[f'ride zone {s0}-{e0} {k}'] = dict(first_picture=first and first[0], distance_to_start_m=first and first[1])
    for sp, c in S.items():
        rec = c['tp'] / max(1, c['tp'] + c['fn']); pre = c['tp'] / max(1, c['tp'] + c['fp'])
        out[sp] = dict(c, recall=round(rec, 2), precision=round(pre, 2), fp_where={k: [v[0], v[-1], len(v)] for k, v in c['fp_where'].items()}); print(sp, {k: v for k, v in out[sp].items()})
    for k, v in out.items():
        if k.startswith('ride zone'): print(k, v)
    save(os.path.join(HERE, 'out', 'switch_eval.json'), dict(out, logs={k: v for k, v in logs.items()}), indent=0)
