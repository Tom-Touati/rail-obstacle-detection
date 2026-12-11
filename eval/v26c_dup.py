"""v26c on the variants: rows of blob objects beside what v25 reports. python eval/v26c_dup.py RUNDIR TAG PKGDIR D1 D2 ..."""
import collections, sys
from v26b_common import *
run, tag, root = sys.argv[1:4]; RIDE = Package(PK + '/ride'); tot = collections.Counter(); E = []
for p in sys.argv[4:]:
    Q = Package(f'{root}/{p}'); shift = RIDE.ego.odo_at(int(Q.fr[0]['time_ms'])) - Q.ego.odo_at(int(Q.fr[0]['time_ms'])); tr = json.load(open(Q.path + '/truth.json')); ob = tr['objects']; od = {int(x['time_ms']): Q.ego.odo_at(int(x['time_ms'])) + shift for x in Q.fr}; rows = collections.defaultdict(list)
    for r in csv.DictReader(open(f'{run}/{tag}__{p}.csv')): rows[int(r['time_ms'])].append(r)
    dup = found = fr25 = rear25 = other = extra = two = 0; seen = 1 + (len(ob) > 1 and (ob[1]['feet'] or 'R' in tr['radar'])); first = None; rear = ob[1] if len(ob) > 1 else None; ids = collections.Counter()
    for t, o in od.items():
        a = [r for r in rows[t] if float(r['confidence']) >= .3 and r['object_id'][0] != 'b' and float(r['range_m']) < 250]; b = [r for r in rows[t] if r['object_id'][0] == 'b']
        fr25 += any(abs(float(r['range_m']) + o - ob[0]['s']) < 5 for r in a); rear25 += rear is not None and any(abs(float(r['range_m']) + o - rear['s']) < 1.5 for r in a); hr = False
        nb = sum(-12 < float(r['range_m']) + o - ob[0]['s'] < 30 for r in b); na = sum(-12 < float(r['range_m']) + o - ob[0]['s'] < 30 for r in a); extra += max(0, na + nb - max(seen, na)); two += len(ob) > 1 and ob[1]['feet'] and na + nb >= 2
        for r in b:
            z, la = float(r['range_m']), float(r['lateral_m']); ids[(r['object_id'], round(z + o - ob[0]['s']), la)] += 1
            # whose is it? by its place across the track, then by distance
            c = [x for x in ob if x['feet'] and abs(x['lat'] - la) < (.9 if x['kind'] == 'beam' else .4)] or ob; w = min(c, key=lambda x: abs(x['s'] - o - z)); e = z - (w['s'] - o); E.append((w['s'] - o, e))
            rep = any(abs(float(x['range_m']) + o - w['s']) < (1.5 if rear is not None else 5) for x in a)        # v25 already has this very object
            if rep: dup += 1
            elif w is rear: hr = True
            else: other += 1
        found += hr
    n = len(od); tot.update(dup=dup, found=found, n=n, extra=extra, two=two)
    print(f"{p} {tr['half']} front {ob[0]['kind']} {ob[0]['lat']:+.1f}" + (f", rear {rear['kind']} {rear['lat']:+.1f} {rear['s'] - ob[0]['s']:.0f} m behind, feet {'visible' if rear['feet'] else 'hidden'}" if rear else ', alone') + f", radar {tr['radar']}: of {n} frames v25 reports front {fr25} rear {rear25}; blob rows: duplicate {dup}, rear (visible, not in v25) {found}, front not in v25 {other}; ROWS TOO MANY {extra}, both visible objects reported {two}", dict(ids.most_common(4)))
e = np.array([abs(x[1]) for x in E if x[0] >= 100]); e2 = np.array([abs(x[1]) for x in E if x[0] < 100])
print(f'{tag}: rows too many {tot["extra"]}, frames with both visible objects reported {tot["two"]}; duplicates {tot["dup"]} rows, rear found {tot["found"]} frames; place error 90 %: above 100 m {np.percentile(e, 90) if len(e) else -1:.1f} (n {len(e)}), below {np.percentile(e2, 90) if len(e2) else -1:.1f} (n {len(e2)})')
