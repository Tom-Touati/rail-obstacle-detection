"""v26d mark 2 and 3: seconds in which a blob-object row is wrong. python eval/v26d_count.py RUNDIR TAG pkg ...
wrong = outside 5 m / 3 % of every object (misplaced or nothing there), or a second row on an object that v25 reports in the same frame (its row within 5 m / 3 % of the same object); 'nothing' = farther than 15 m / 10 % from every object."""
import collections, sys
from v26b_common import *
from v26c_own import WIDE, GATE, K
run, tag = sys.argv[1:3]; T = [0.0] * 5
for p in sys.argv[3:]:
    Q = Package(PK + '/ride' if p == 'ride' else f"{os.environ.get('SCENES', PK + '/synth')}/{p}"); ob = [] if p == 'ride' else json.load(open(Q.path + '/truth.json'))['objects']; plane = K if ob and ob[0].get('rail_plane', True) else 1.0
    ob = [x['s'] for x in ob] + [x['s_label_m'] for x in json.load(open(PKG + '/eval/labels/objects.json'))['objects'] if x.get('hazard')]; rows = collections.defaultdict(list); n = [0, 0, 0, 0]; ids = collections.Counter()
    for r in csv.DictReader(open(f'{run}/{tag}__{p}.csv')): rows[int(r['time_ms'])].append(r)
    last = int(os.environ.get('LAST', 10 ** 9)) if p == 'ride' else 10 ** 9; m = 0
    for x in Q.fr:
        if int(x['index']) > last: continue
        t = int(x['time_ms']); o = Q.ego.odo_at(t); m += 1; w = [False] * 3
        for b in rows[t]:
            if b['object_id'][0] != 'b': continue
            z = float(b['range_m']) / plane; d = min(abs(s - o - z) for s in ob); s = min(ob, key=lambda s: abs(s - o - z)); dup = any(a['object_id'][0] != 'b' and float(a['confidence']) >= .3 and abs(s - o - float(a['range_m'])) <= GATE(s - o) for a in rows[t])
            w[0] |= d > GATE(z) and d <= WIDE(z); w[1] |= d > WIDE(z); w[2] |= dup
            if d > GATE(z) or dup: ids[(b['object_id'], round(z + o), 'dup' if dup else 'off')] += 1
        for k in range(3): n[k] += w[k]
        n[3] += any(w)
    for k in range(4): T[k] += .2 * n[k]
    T[4] += .2 * m; print(f'  {p}: {.2 * m:.0f} s; misplaced {.2 * n[0]:.1f}, nothing there {.2 * n[1]:.1f}, second row {.2 * n[2]:.1f}, any {.2 * n[3]:.1f} s', dict(ids.most_common(4)))
print(f'{tag}: {T[4] / 60:.2f} min, wrong rows {T[3]:.1f} s = {600 * T[3] / T[4]:.1f} s per 10 min; nothing there {T[1]:.1f} s')
