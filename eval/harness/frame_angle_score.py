"""Score frame_angle.py's clusters against the switch labels. A cluster belongs to a label when its start lies in [s0 - 15, s1 + 15]; per label the
cluster with most pictures. start error = cluster start - the blade-tip end (points_at), end error = cluster end - the other end; ends within
10 m counted over both ends. 'first within 10 m': members in picture order, running median of touches from the 4th accepted picture on; the
range (blade-tip end - odo) of the first picture after which it is within 10 m. False = clusters outside every label, per km.
python frame_angle_score.py <dir> <labels json> <TUNING|VALIDATION>"""
import json, sys, os, numpy as np
D, LABP, WHICH = sys.argv[1:4]; LAB = json.load(open(LABP, encoding='utf-8'))
SETS = dict(TUNING=['ride', 'x_rg13_A', 'x_rg05a_A', 'x_rg55_A'], VALIDATION=['x_rg48_A', 'x_rg54_A', 'x_rg46_A', 'x_rg57a_A'])
found = n = fs = e10 = 0; km = 0.0; errs = []; fk = {}
for p in SETS[WHICH]:
    d = json.load(open(os.path.join(D, p + '.json'), encoding='utf-8')); km += d['km']; used = set()
    for sw in LAB.get(p, {}).get('switches', []):
        n += 1; a, b = sw['s0'], sw['s1']; tip, oth = (a, b) if sw['points_at'] == 's0' else (b, a)
        m = [(j, c) for j, c in enumerate(d['clusters']) if a - 15 <= c['start'] <= b + 15]; used |= {j for j, _ in m}
        if not m: print(f"  {p:10s} {sw['name'][:26]:26s} tip {tip} other {oth}: not found"); continue
        c = max((c for _, c in m), key=lambda c: c['n']); found += 1; es, ee = c['start'] - tip, c['end'] - oth; e10 += (abs(es) <= 10) + (abs(ee) <= 10)
        mem = sorted(c['members'], key=lambda x: x['i']); first = None
        for k in range(4, len(mem) + 1):
            if abs(np.median([x['st'] for x in mem[:k]]) - tip) <= 10: first = tip - mem[k - 1]['odo']; break
        errs.append((es, ee))
        print(f"  {p:10s} {sw['name'][:26]:26s} tip {tip} other {oth}: start {c['start']:.0f} ({es:+.0f}), end {c['end']:.0f} ({ee:+.0f}), {c['n']} pictures, side {c['side']:+d}, "
              f"first within 10 m {'never' if first is None else '%.0f m ahead' % first}  [{len(m)} clusters]")
    f = [c for j, c in enumerate(d['clusters']) if j not in used]; fs += len(f); fk[p] = (len(f), d['km'])
    if f: print(f"  {p:10s} false: " + ", ".join(f"{c['start']:.0f}-{c['end']:.0f} ({c['n']})" for c in f))
print(f"{WHICH}: found {found}/{n}; ends within 10 m {e10}/{2 * n}; false {fs} in {km:.2f} km ({fs / km:.1f}/km): " + ", ".join(f"{p} {v[0]}/{v[1]:.2f} km" for p, v in fk.items()))
