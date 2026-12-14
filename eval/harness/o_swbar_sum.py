"""o_swbar summary: pooled numbers per setting, nested leave-one-unit-out choice, held-out scores, ride check, figure.  python o_swbar_sum.py PREFIX"""
import collections, json, sys
import numpy as np
SET = ['S0', 'S1', 'S2', 'S3', 'S4', 'S5']
DESC = {'S0': 'current: FAR 0.025, W 0.5, 3 of 5', 'S1': '2 of 5', 'S2': 'W 0.3', 'S3': 'FAR 0.01', 'S4': '2 of 5 + W 0.3', 'S5': '2 of 5 + W 0.3 + FAR 0.01'}
WORDS = ('empty switch', 'object on switch')


def stats(rows, s, units=None):
    R = [r for r in rows if units is None or r['unit'] in units]
    O = [r for r in R if r['kind'] == 'object at switch']; E = [r for r in R if r['kind'] == 'empty switch']
    Ow = [r for r in O if r[f'w_{s}'] in WORDS]; Ew = [r for r in E if r[f'w_{s}'] in WORDS]
    a = sum(r[f'w_{s}'] == 'object on switch' for r in Ow); b = sum(r[f'w_{s}'] == 'empty switch' for r in Ew)
    ba = np.mean([x for x in ((a / len(Ow)) if Ow else None, (b / len(Ew)) if Ew else None) if x is not None]) if (Ow or Ew) else None
    return dict(obj=len(O), obj_w=len(Ow), obj_on=a, emp=len(E), emp_w=len(Ew), emp_ok=b, ba=ba)


def ride_sw1(o, s):
    """rows of the ride's switch-1 track worded 'empty switch' (switch 1 = the first ride track that gets a switch word)"""
    t = sorted(o['ride'].items(), key=lambda kv: kv[1][0]['k']); return [sum(r[f'w_{s}'] == 'empty switch' for r in v) for _, v in t]


def main():
    pre = sys.argv[1]; o = json.load(open(pre + '.json', encoding='utf-8')); rows = o['rows']; units = sorted({r['unit'] for r in rows}) + ['ride']; out = dict(check=o['check'])
    out['pooled'] = {s: stats(rows, s) for s in SET}; out['ride'] = {s: ride_sw1(o, s) for s in SET}
    out['per_unit'] = {u: {s: stats(rows, s, {u}) for s in SET} for u in units if u != 'ride'}
    folds = {}
    for u in units:
        tr = [x for x in units if x != u and x != 'ride']; base = out['ride']['S0']
        ok = [s for s in SET if u == 'ride' or out['ride'][s][0] >= base[0]]
        sc = {s: stats(rows, s, set(tr))['ba'] for s in ok}; best = max(ok, key=lambda s: (round(sc[s], 9), -SET.index(s)))
        folds[u] = dict(train_ba={s: round(v, 4) for s, v in sc.items()}, chosen=best, held=stats(rows, best, {u}) if u != 'ride' else None, held_S0=stats(rows, 'S0', {u}) if u != 'ride' else None, ride=out['ride'][best] if u == 'ride' else None)
    out['folds'] = folds
    # held-out pooled: every unit scored with the setting chosen without it
    H = [r for u in units if u != 'ride' for r in rows if r['unit'] == u and True]
    hs = collections.Counter(); h0 = collections.Counter()
    for u in units:
        if u == 'ride': continue
        for k, v in stats(rows, folds[u]['chosen'], {u}).items():
            if k != 'ba': hs[k] += v
        for k, v in stats(rows, 'S0', {u}).items():
            if k != 'ba': h0[k] += v
    out['heldout'] = dict(nested=hs, current=h0)
    # bands for objects at switches
    out['bands'] = {}
    for s in SET:
        for b, a0, a1 in (('0-150', 0, 150), ('150-300', 150, 300), ('300+', 300, 1e9)):
            O = [r for r in rows if r['kind'] == 'object at switch' and a0 <= r['z'] < a1]
            out['bands'][f'{s}|{b}'] = dict(n=len(O), on=sum(r[f'w_{s}'] == 'object on switch' for r in O), es=sum(r[f'w_{s}'] == 'empty switch' for r in O), none=sum(r[f'w_{s}'] not in WORDS for r in O))
    hb = {}
    for b, a0, a1 in (('0-150', 0, 150), ('150-300', 150, 300), ('300+', 300, 1e9)):
        O = [r for r in rows if r['kind'] == 'object at switch' and a0 <= r['z'] < a1]
        hb[b] = dict(n=len(O), nested_on=sum(r[f"w_{folds[r['unit']]['chosen']}"] == 'object on switch' for r in O), cur_on=sum(r['w_S0'] == 'object on switch' for r in O), none=sum(r['w_S0'] not in WORDS for r in O))
    out['heldout_bands'] = hb
    oth = collections.Counter((r['unit'], r['kind'], r['w_S0'], r[f"w_{folds[r['unit']]['chosen']}"]) for r in rows if r['kind'] not in ('object at switch', 'empty switch') and (r['w_S0'] in WORDS))
    out['other'] = [list(k) + [v] for k, v in oth.items()]
    out['ride_tracks'] = {i: dict(k=[v[0]['k'], v[-1]['k']], z=[v[0]['z'], v[-1]['z']], n=len(v), **{s: dict(collections.Counter(r[f'w_{s}'] for r in v)) for s in SET}) for i, v in o['ride'].items()}
    json.dump(out, open(pre + '_sum.json', 'w', encoding='utf-8'), indent=1, default=float); print(json.dumps(out, indent=1, default=float)[:9000])


if __name__ == '__main__':
    main()
