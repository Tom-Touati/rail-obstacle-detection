"""Whole-system look at scenes: alarms (confidence >= 0.3) per object and false alarms, from inject.py result files.  python eval/v26b_system.py RUNDIR TAG1,TAG2 scenC scenD ..."""
import collections, sys
from v26b_common import *
gate = lambda r: max(5.0, 0.03 * r)
run, tags, pk = sys.argv[1], sys.argv[2].split(','), sys.argv[3:]
tot = collections.defaultdict(lambda: [0.0, 0.0])
for p in pk:
    K = Package(f'{PK}/synth/{p}'); obs = json.load(open(K.path + '/truth.json'))['objects']; T = [int(f['time_ms']) for f in K.fr]; od = [K.ego.odo_at(t) for t in T]
    print(p)
    for o in obs:
        o['kind'] = o.get('kind', 'person')
    res = {}
    for t in tags:
        rows = collections.defaultdict(list)
        for r in csv.DictReader(open(f'{run}/{t}__{p}.csv')):
            rows[int(r['time_ms'])].append(r)
        al = {o['name']: [] for o in obs}; fa = collections.Counter(); faf = set(); src = collections.defaultdict(set)
        for ti, od_ in zip(T, od):
            hit = set()
            for r in rows[ti]:
                if float(r['confidence']) < 0.3:
                    continue
                m = [o for o in obs if abs(o['s'] - od_ - float(r['range_m'])) <= gate(o['s'] - od_)]
                for o in m:
                    hit.add(o['name']); src[o['name']].add(r['object_id'][0])
                if not m and od_ <= 1200:
                    fa[(r['object_id'], round((od_ + float(r['range_m'])) / 10) * 10)] += 1; faf.add(ti)
            for o in obs:
                z = o['s'] - od_
                if 0 < z < 900:
                    al[o['name']].append((z, o['name'] in hit))
        res[t] = (al, fa, faf, src)
    for o in obs:
        if abs(o['lat']) > 1.5:
            continue
        line = f"  {o['name']:13s}"
        for t in tags:
            a = res[t][0][o['name']]; st = next((a[k][0] for k in range(9, len(a)) if sum(x[1] for x in a[k - 9:k + 1]) >= 8), None)
            sh = [np.mean([h for z, h in a if lo <= z < hi]) if any(lo <= z < hi for z, _ in a) else np.nan for lo, hi in ((0, 100), (100, 200), (200, 400))]
            line += f" | {t:>5s} steady alarm {('%4.0f m' % st) if st else '  -   '} share 0-100 {sh[0]:.2f} 100-200 {sh[1]:.2f} 200-400 {sh[2]:.2f} {''.join(sorted(res[t][3][o['name']])):3s}"
        print(line)
    for t in tags:
        print(f"  false alarm {t}: {0.2 * len(res[t][2]):.1f} s", [(k[0], k[1], n) for k, n in res[t][1].most_common(6)])
