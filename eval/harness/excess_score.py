"""Score excess.py's pieces against the switch labels. Per labelled switch: the largest piece (by area) overlapping the label +-15 m: touch,
start = touch point - label start, end = separation / corridor exit - label end, slope (fixed 2.0-3.8 m window) and whole-piece slope, area,
length, switch verdict. False switches = pieces classified switch outside every label; also 'candidates' = touching pieces >= 8 m long outside
labels (what the angle test has to reject). python excess_score.py <exc dir> <labels json>"""
import json, sys, os
D, LABP = sys.argv[1:3]; LAB = json.load(open(LABP, encoding='utf-8'))
TUNE = ['ride', 'x_rg13_A', 'x_rg05a_A', 'x_rg55_A']; VAL = ['x_rg48_A', 'x_rg54_A', 'x_rg46_A', 'x_rg57a_A']
for name, P in (('TUNING', TUNE), ('VALIDATION', VAL)):
    found = n = fs = cand = 0; km = 0.0; print('==', name)
    for p in P:
        d = json.load(open(os.path.join(D, p + '.json'), encoding='utf-8')); km += d['km']; used = set()
        for sw in LAB.get(p, {}).get('switches', []):
            a, b = sw['s0'], sw['s1']; n += 1
            m = [(i, x) for i, x in enumerate(d['pieces']) if x['s1'] > a - 15 and x['s0'] < b + 15]; used |= {i for i, _ in m}
            if not m: print(f"  {p:10s} {sw['name'][:28]:28s} {a}-{b}: no piece"); continue
            x = max((x for _, x in m), key=lambda x: x['area']); ok = any(x_['switch'] for _, x_ in m); found += ok
            print(f"  {p:10s} {sw['name'][:28]:28s} {a}-{b}: {'FOUND' if ok else 'not found'}  largest piece {x['s0']:.0f}-{x['s1']:.0f} side {x['side']:+d} "
                  f"touch {x['touch']} at {x['s_touch']:.0f} ({x['s_touch']-a:+.0f}), end {x['s_end']:.0f} ({x['s_end']-b:+.0f}), slope {x['slope']} (all {x['slope_all']}), "
                  f"outer max {x['outer_max']} m, area {x['area']} m2, length {x['length']} m  [{len(m)} pieces]")
        f = [x for i, x in enumerate(d['pieces']) if i not in used]
        fs += sum(x['switch'] for x in f); c = [x for x in f if x['touch'] and x['length'] >= 8]; cand += len(c)
        print(f"  {p:10s} outside labels: {sum(x['switch'] for x in f)} switch, {len(c)} touching >= 8 m candidates in {d['km']:.2f} km")
    print(f"{name}: found {found}/{n}; false switches {fs} ({fs/km:.1f}/km); touching >= 8 m candidates outside labels {cand} ({cand/km:.1f}/km) in {km:.2f} km")
