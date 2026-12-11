"""v26b, whole system on scenes (inject.py result files): per object the steady alarm distance (confidence >= 0.3 in 8 of 10 frames) and the false-alarm seconds, v25 against v26b.
Camera-only rows (c*, b*) are read on the ballast plane, the pasted objects stand on the rail-top plane: their distance is divided by 1.04 before comparing, for both systems.
    python eval/v26c_system.py RUNDIR TAG1,TAG2 scenE ..."""
import collections, sys
from v26b_common import *
from v26c_own import WIDE, GATE, K
run, tags, pk = sys.argv[1], sys.argv[2].split(','), sys.argv[3:]; SUM = {t: [0.0, 0.0, 0.0, 0.0] for t in tags}; ERR = collections.defaultdict(list)
f = lambda v: '-' if v is None else f'{v:.0f}'
for p in pk:
    Q = Package(PK + '/ride' if p == 'ride' else f"{os.environ.get('SCENES', PK + '/synth')}/{p}"); obs = [dict(name=o['name'], s=o['s_label_m'], lat=0.0 if o.get('hazard') else 9.0) for o in json.load(open(PKG + '/eval/labels/objects.json'))['objects']] if p == 'ride' else json.load(open(Q.path + '/truth.json'))['objects']; plane = 1.0 if p == 'ride' else (K if obs[0].get('rail_plane', True) else 1.0); T = [int(x['time_ms']) for x in Q.fr]; shown = {o['name'] for o in obs}; obs += [] if p == 'ride' else [dict(name=o['name'], s=o['s_label_m'], lat=0.0) for o in json.load(open(PKG + '/eval/labels/objects.json'))['objects'] if o.get('hazard')]; od = [Q.ego.odo_at(t) for t in T]; on = [o for o in obs if abs(o['lat']) < 1.5 and o['name'] in shown]; R = {}
    for t in tags:
        rows = collections.defaultdict(list)
        for r in csv.DictReader(open(f'{run}/{t}__{p}.csv')): rows[int(r['time_ms'])].append(r)
        h = {o['name']: [] for o in on}; places = collections.defaultdict(list)
        for i, (ti, o_) in enumerate(zip(T, od)):
            wide, strict, bad, mis, cam = set(), set(), False, False, collections.Counter()
            for r in rows[ti]:
                if float(r['confidence']) < .3: continue
                c = r['object_id'][0]; z = float(r['range_m']) / (plane if c in 'bc' else 1.0); d = sorted((abs(o['s'] - o_ - z), o['name'], z - (o['s'] - o_)) for o in obs)
                w = WIDE(z) if c in 'bc' else GATE(z)
                if d[0][0] <= w:
                    wide |= {n for e, n, _ in d if e <= (GATE(z) if c not in 'bc' else w) and e <= d[0][0] + 3}; strict |= {n for e, n, _ in d if e <= GATE(z)}; mis |= d[0][0] > GATE(z); cam[d[0][1]] += 1
                    if c == 'b': ERR[t].append((p, d[0][1], z, d[0][2]))
                else:
                    bad = True; places[(r['object_id'], round(o_ + z, -1))].append(i)
            SUM[t][0] += .2; SUM[t][1] += .2 * bad; SUM[t][2] += .2 * mis; SUM[t][3] += .2 * any(v > 1 for v in cam.values())
            for o in on:
                z = o['s'] - o_
                if 0 < z < 900: h[o['name']].append((z, o['name'] in wide, o['name'] in strict))
        R[t] = ({n: [next((x[q][0] for q in range(9, len(x)) if sum(b[w] for b in x[q - 9:q + 1]) >= 8), None) for w in (1, 2)] + [np.mean([b[1] for b in x if 30 <= b[0] < 200] or [np.nan])] for n, x in h.items()}, {k: len(v) for k, v in places.items()})
    print(p)
    for o in on: print(f"  {o['name']:13s}" + ' | '.join(f"{t}: steady alarm {f(R[t][0][o['name']][0]):>4s} m (5 m / 3 % rule {f(R[t][0][o['name']][1]):>4s}), share 30-200 m {R[t][0][o['name']][2]:.2f}" for t in tags))
    for t in tags: print(f'  false places {t}:', dict(sorted(R[t][1].items(), key=lambda v: -v[1])[:8]))
for t in tags: print(f'{t}: {SUM[t][0] / 60:.1f} min, false alarm {SUM[t][1]:.1f} s, misplaced object {SUM[t][2]:.1f} s, two rows on one object {SUM[t][3]:.1f} s')
for t, e in ERR.items():
    for lo, hi in ((0, 100), (100, 250)):
        x = np.array([v[3] for v in e if lo <= v[2] < hi])
        if len(x): print(f'  {t} place error of blob objects {lo}-{hi} m: median {np.median(x):+.1f}, 90 % within {np.percentile(np.abs(x), 90):.1f} m (n {len(x)})')
