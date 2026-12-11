"""Every blob-object row that stands beside an alarm row of v25 within 25 m.  python eval/v26c_list.py RUNDIR TAG scenX ..."""
import collections, sys
from v26b_common import *
run, tag = sys.argv[1:3]
for p in sys.argv[3:]:
    Q = Package(PK + '/ride' if p == 'ride' else f'{PK}/synth/{p}'); T = {int(x['time_ms']): i for i, x in enumerate(Q.fr)}; rows = collections.defaultdict(list); out = collections.OrderedDict()
    for r in csv.DictReader(open(f'{run}/{tag}__{p}.csv')): rows[int(r['time_ms'])].append(r)
    for t, rs in sorted(rows.items()):
        for b in rs:
            if b['object_id'][0] == 'b':
                o = Q.ego.odo_at(t); near = sorted((abs(float(a['range_m']) - float(b['range_m'])), a['object_id'], round(float(a['range_m']) + o), a['confidence']) for a in rs if a['object_id'][0] != 'b' and float(a['confidence']) >= .3)
                out.setdefault(b['object_id'], []).append((T[t], round(float(b['range_m'])), round(o + float(b['range_m'])), b['lateral_m'], near[0][1:] if near and near[0][0] < 25 else None))
    for k, v in out.items(): d = [x for x in v if x[4]]; print(p, k, len(v), 'rows', v[0], v[-1], '| beside an alarm:', len(d), d[:1], d[-1:])
