"""v26b DEV / CHECK table from stored runs: steady blob objects on outside sequences: distance, place error, false-alarm seconds.  python eval/v26c_dev.py RUN.json OBJ.json [--v]"""
import collections, json, sys
import numpy as np
DT = lambda q: .5 if q in ('54', '55') else 1.0


def table(R, T, v=False):
    by = collections.defaultdict(list); out = dict(obj={}, fa={}, places=[])
    for r in R: by[r['seq']].append(r)
    for seq, rs in by.items():
        obs = T.get(seq, []); gate = lambda z: max(5.0, .03 * z); fa = set(); fa25 = set(); ig = []; mv = sum(b['odo'] - a['odo'] > .05 for a, b in zip(rs, rs[1:])); pl = collections.defaultdict(list)
        st = {o['name']: [None, None, []] for o in obs}
        for r in rs:
            for a in r['alone'] + r['person']:
                s = r['odo'] + a['range_m']; m = [o for o in obs if o['s'] - gate(a['range_m']) <= s <= o['s'] + o.get('len', 0) + gate(a['range_m'])]
                w = 0 if a['object_id'][0] == 'b' else 1
                if any(i[0] <= r['n'] <= i[1] for o in obs for i in o.get('ignore', [])): continue
                for o in m:
                    if st[o['name']][w] is None: st[o['name']][w] = round(o['s'] - r['odo'], 1)
                    if w == 0: st[o['name']][2].append(s - o['s'])
                if not m:
                    (fa if w == 0 else fa25).add(r['n']); pl[a['object_id']].append((r['n'], round(s, 1), a['range_m']))
        for n, x in st.items(): out['obj'][(seq, n)] = (x[1], x[0], round(float(np.median(np.abs(x[2]))), 1) if x[2] else None, round(float(np.max(np.abs(x[2]))), 1) if x[2] else None)
        out['fa'][seq] = dict(new=len(fa) * DT(seq), v25=len(fa25) * DT(seq), total=len(rs) * DT(seq), moving=mv * DT(seq), metres=round(rs[-1]['odo'] - rs[0]['odo']))
        out['places'] += [(seq, k, len(x), x[0]) for k, x in pl.items()]
    return out


if __name__ == '__main__':
    R, T = json.load(open(sys.argv[1])), json.load(open(sys.argv[2])); o = table(R, T)
    for k, x in o['obj'].items(): print(f"  {k[0]:4s}{k[1]:16s} v25 person {x[0]}  blob object from {x[1]} m  place error median {x[2]} max {x[3]} m")
    for k, x in o['fa'].items(): print('  ', k, x)
    f = o['fa'].values(); tot = sum(x['total'] for x in f) / 60; print(f"  false-alarm seconds new {sum(x['new'] for x in f):.0f} (v25 {sum(x['v25'] for x in f):.0f}) in {tot:.1f} min = {10 * sum(x['new'] for x in f) / tot:.1f} s per 10 min; {sum(x['metres'] for x in f)} m; places", o['places'])
