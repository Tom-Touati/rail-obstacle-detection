"""N20b tables by eval/out/n20b_plan.md: python suite20.py <dir with v25__* n9__* n20__* summaries>"""
import glob, json, os, sys
from collections import defaultdict
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from blob_study_score import REAL, ride_metrics, suite_metrics  # noqa: E402
D = sys.argv[1]; V = ['v25', 'n9', 'n20']; J = defaultdict(dict)
for f in glob.glob(D + '/*__*/summary.json'):
    s, p = os.path.basename(os.path.dirname(f)).split('__', 1); J[p][s] = json.load(open(f, encoding='utf-8'))
P = sorted(p for p, v in J.items() if set(V) <= set(v)); grp = lambda p: 'ride' if p == 'ride' else 'ride stressed' if p.startswith('ride') else 'A-J' if '__' not in p else 'A-J stressed'


def persons(d, p):
    """per person that counts: frames and alarm frames at 200-700 m, first steady alarm"""
    real = REAL if not p.startswith('ride') else set(); out = {}
    for k, o in d['objects'].items():
        if o.get('hazard') and o['class'] == 'person' and k not in real:
            c = o['conf>=0.3']['any_class']; b = c['coverage_by_band']; n = sum(b[x]['n_frames'] for x in ('200-400', '400-700')); out[k] = (n, sum(b[x]['matched'] for x in ('200-400', '400-700')), b['200-400']['n_frames'], b['200-400']['matched'], c.get('first_sustained_range_m') or 0.0)
    return out


def row(ps, s):
    M = [suite_metrics(J[p][s], p) for p in ps]; E = [v for p in ps for v in persons(J[p][s], p).values()]; n, m, n2, m2 = (sum(e[i] for e in E) for i in range(4)); w = sum(J[p][s]['false_alarms']['conf>=0']['person_rows_not_on_person'] for p in ps)
    return dict(fa=sum(x['fa'] for x in M), alarmed=sum(x['alarmed'] for x in M), n=sum(x['n'] for x in M), share=100 * m / max(1, n), near=100 * m2 / max(1, n2), far=100 * (m - m2) / max(1, n - n2), wrong=w, first=float(np.mean([e[4] for e in E])) if E else 0.0, np=len(E))


print(f'{len(P)} packages\n\n| packages | version | false-alarm s | hazards alarmed | persons with an alarm at 200-700 m (200-400 / 400-700) | wrong person rows | mean first steady alarm, persons, m |\n|---|---|---|---|---|---|---|'); R = {}
for g in ('all', 'A-J', 'A-J stressed', 'ride', 'ride stressed'):
    ps = [p for p in P if g == 'all' or grp(p) == g]
    for s in V if ps else []:
        r = R[(g, s)] = row(ps, s); print(f"| {g} ({len(ps)}) | {s} | {r['fa']:.1f} | {r['alarmed']} of {r['n']} | {r['share']:.1f} % ({r['near']:.1f} / {r['far']:.1f}) | {r['wrong']} | {r['first']:.0f} ({r['np']}) |")
a, b = R[('all', 'n9')], R[('all', 'n20')]; print(f"\nPass rule against N9 alone: false alarms {100 * (b['fa'] / a['fa'] - 1):+.1f} % (needed -20): {b['fa'] <= .8 * a['fa']}; hazards {b['alarmed'] - a['alarmed']:+d} (needed -3 or better): {b['alarmed'] >= a['alarmed'] - 3}; person share {b['share'] - a['share']:+.1f} points (needed 0 or better): {b['share'] >= a['share']}\n")
T = {s: defaultdict(int) for s in V}
for p in P:
    for s in V:
        for k, x in J[p][s]['false_alarms']['conf>=0.3']['by_target'].items():
            T[s][k.split('@')[-1]] += x['frames']
print('False-alarm frames by target:', {k: [T[s][k] for s in V] for k in sorted(set().union(*T.values()), key=lambda k: -T['n9'][k])[:12]}); print('\nRide:', json.dumps({s: {k: (v if not isinstance(v, dict) else {a: (b if not isinstance(b, dict) else {c: (round(d, 2) if d is not None else None) for c, d in b.items()}) for a, b in v.items()}) for k, v in ride_metrics(J['ride'][s]).items()} for s in V}, indent=0) if 'ride' in P else '')
print('\n| package | false-alarm s v25 / N9 / N20b | hazards | persons 200-700 m % | first steady alarm per person, m |\n|---|---|---|---|---|')
for p in P:
    r = [row([p], s) for s in V]; e = [persons(J[p][s], p) for s in V]; print(f"| {p} | {' / '.join(f'{x['fa']:.1f}' for x in r)} | {' / '.join(str(x['alarmed']) for x in r)} of {r[0]['n']} | {' / '.join(f'{x['share']:.0f}' for x in r)} | " + '; '.join(f"{k} {' / '.join(f'{q[k][4]:.0f}' for q in e)}" for k in e[0]) + ' |')
