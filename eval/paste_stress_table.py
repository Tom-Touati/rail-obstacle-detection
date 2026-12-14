"""Old vs realistic person pastes on the same scenes (stress test, eval/out/paste_realism_prereg.md section 7).
Reads run_suite summaries <root>/<sol>__<pkg>/summary.json; pkg scenX = old paste, scenX_real = realistic, scenX_neutral = ride-neutral.
    python eval/paste_stress_table.py <root> > table.md
Per person object (class person, hazard, not a real ride object): first sustained person-label range (>= 0.3), first sustained alarm
range (any class, >= 0.3), coverage by band (any class, >= 0.3, matched / frames), plus false-alarm seconds per package.
A miss counts as 0 m in the means (suite_table convention) and is also counted separately."""
import glob, json, os, sys
from collections import defaultdict
root = sys.argv[1]
REAL = {'person_near', 'person_far', 'tripod', 'turnout_1', 'turnout_2'}
BANDS = ('0-100', '100-200', '200-400')
S = defaultdict(dict)
for f in glob.glob(os.path.join(root, '*__*', 'summary.json')):
    sol, pkg = os.path.basename(os.path.dirname(f)).split('__', 1)
    S[pkg][sol] = json.load(open(f, encoding='utf-8'))


def persons(d):
    out = {}
    for k, o in d['objects'].items():
        if o.get('class') != 'person' or not o.get('hazard') or k in REAL:
            continue
        c3 = o.get('conf>=0.3', {}); a = c3.get('any_class', {}); p = c3.get('as_person', {})
        cov = a.get('coverage_by_band', {}); allcov = o.get('conf>=0', {}).get('any_class', {}).get('coverage_by_band', {})
        if not any(allcov.get(b, {}).get('n_frames', 0) for b in BANDS + ('400-700',)):
            continue
        out[k] = dict(person=p.get('first_sustained_range_m'), alarm=a.get('first_sustained_range_m'),
                      cov={b: (cov.get(b, {}).get('matched', 0), allcov.get(b, cov.get(b, {})).get('n_frames', cov.get(b, {}).get('n_frames', 0))) for b in BANDS})
    return out


def fa(d):
    return d['false_alarms'].get('conf>=0.3', {}).get('seconds_under_false_alarm') or 0.0


mean = lambda xs: sum(xs) / len(xs) if xs else float('nan')
scenes = sorted({p[:5] for p in S if p.startswith('scen') and '__' not in p})
print('| scene | sol | paste | persons | person-label m (mean with misses as 0 / mean of detected, misses) | alarm m (mean with misses as 0 / of detected, misses) | cov 0-100 | 100-200 | 200-400 | FA s |')
print('|---|---|---|---|---|---|---|---|---|---|')
tot = defaultdict(lambda: defaultdict(list))
for sc in scenes:
    for sol in ('v16', 'v20'):
        for kind, pkg in (('old', sc), ('realistic', sc + '_real'), ('ride-neutral', sc + '_neutral'), ('old-same-encoder', sc + '_oldenc')):
            d = S.get(pkg, {}).get(sol)
            if not d:
                continue
            P = persons(d)
            if not P:
                continue
            pd = [v['person'] for v in P.values() if v['person'] is not None]; ad = [v['alarm'] for v in P.values() if v['alarm'] is not None]
            pm = [v['person'] or 0 for v in P.values()]; am = [v['alarm'] or 0 for v in P.values()]
            cv = []
            for b in BANDS:
                m = sum(v['cov'][b][0] for v in P.values()); n = sum(v['cov'][b][1] for v in P.values())
                cv.append(m / n if n else float('nan'))
            print(f"| {sc[4]} | {sol} | {kind} | {len(P)} | {mean(pm):.0f} / {mean(pd):.0f} ({sum(v['person'] is None for v in P.values())}) | {mean(am):.0f} / {mean(ad):.0f} ({sum(v['alarm'] is None for v in P.values())}) | "
                  f"{cv[0]:.2f} | {cv[1]:.2f} | {cv[2]:.2f} | {fa(d):.1f} |")
            for grp in (['AFG'] if sc[4] in 'AFG' else []) + (['ALL'] if kind in ('old', 'realistic') else []):
                t = tot[(sol, kind, grp)]
                t['pm'] += pm; t['am'] += am; t['pd'] += pd; t['ad'] += ad; t['fa'].append(fa(d)); t['n'].append(len(P))
                for b in BANDS:
                    t['m' + b].append(sum(v['cov'][b][0] for v in P.values())); t['n' + b].append(sum(v['cov'][b][1] for v in P.values()))
print()
print('Totals over person objects. AFG = scenes A, F, G (all pastes comparable); ALL = scenes A, B, D, E, F, G, I, J (old vs realistic only). Means: misses as 0 m / detected only.')
print()
print('| scenes | sol | paste | person objects | person-label m | alarm m | cov 0-100 | 100-200 | 200-400 | FA s (sum) |')
print('|---|---|---|---|---|---|---|---|---|---|')
for (sol, kind, grp), t in sorted(tot.items(), key=lambda kv: (kv[0][2], kv[0][0], kv[0][1])):
    cv = [sum(t['m' + b]) / max(1, sum(t['n' + b])) for b in BANDS]
    print(f"| {grp} | {sol} | {kind} | {sum(t['n'])} | {mean(t['pm']):.0f} / {mean(t['pd']):.0f} | {mean(t['am']):.0f} / {mean(t['ad']):.0f} | {cv[0]:.2f} | {cv[1]:.2f} | {cv[2]:.2f} | {sum(t['fa']):.1f} |")
