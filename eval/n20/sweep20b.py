"""N20b, post hoc: the same rows at other alarm thresholds, to compare the versions at equal false-alarm time. python sweep20b.py <summary dir made with --conf 0 .2 .25 ...>"""
import glob, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); from suite_table import REAL  # noqa: E402
D = sys.argv[1]; T = (.15, .2, .25, .3, .35, .4, .5, .6, .7, .8); print('| version | alarm from | false-alarm s | hazards alarmed of 289 | persons 200-700 m | 400-700 m | without the child scenes |\n|---|---|---|---|---|---|---|')
for s in ('n9', 'n20'):
    J = {os.path.basename(os.path.dirname(f)).split('__', 1)[1]: json.load(open(f, encoding='utf-8')) for f in glob.glob(f'{D}/{s}__*/summary.json')}
    for t in T:
        fa = al = n = m = n4 = m4 = nc = mc = 0
        for p, d in J.items():
            k = f'conf>={t}'; fa += d['false_alarms'][k]['seconds_under_false_alarm']
            for nm, o in d['objects'].items():
                if not o.get('hazard') or (nm in REAL and not p.startswith('ride')):
                    continue
                a = o[k]['any_class']; b = a['coverage_by_band']; near = any(b[x]['n_frames'] for x in ('0-100', '100-200', '200-400', '400-700')); al += bool(near and a.get('first_sustained_range_m') is not None)
                if o['class'] == 'person':
                    x, y = (sum(b[q][z] for q in ('200-400', '400-700')) for z in ('n_frames', 'matched')); n += x; m += y; n4 += b['400-700']['n_frames']; m4 += b['400-700']['matched']
                    if 'child' not in nm.lower():
                        nc += x; mc += y
        print(f'| {s} | {t} | {fa:.0f} | {al} | {100 * m / n:.1f} % | {100 * m4 / n4:.1f} % | {100 * mc / nc:.1f} % |')
