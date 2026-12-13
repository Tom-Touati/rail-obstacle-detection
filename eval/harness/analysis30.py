"""The comparison table of several versions from their eval30.json files (markdown, one column per version).   python analysis30.py RUNS_DIR VERSION...
Never reads evaluate.py."""
import json, os, sys

fm = lambda x, d=0: 'never' if x is None else f'{x:.{d}f}'


def rows(J):
    r = J['ride']; h = r['headline']; X = J.get('external') or {}; S = X.get('summary', {}); E = J.get('rules') or {}; L = J.get('latency') or {}; out = []; a = lambda k, v: out.append((k, str(v)))
    a("ride: near / far worker classified 'person' at 1x (threshold)", f"{fm(h[1]['near_classified'])} / {fm(h[1]['far_classified'])} ({fm(h[1]['thr'], 2)})")
    hf = r.get('headline_full_count')
    if hf: a("ride: the same with the threshold matched on the FULL false-alarm count (every picture, the echo as the echo)", f"{fm(hf[1]['near_classified'])} / {fm(hf[1]['far_classified'])} ({fm(hf[1]['thr'], 2)})")
    f1 = r['false_alarms'].get('1x', {}).get('all')
    if f1: a('ride: false alarms at the own 1x threshold: events, s per min', f"{f1['events']}, {f1['s_per_min']}")
    a('ride: the same at 0.5x; at 2x', f"{fm(h[0]['near_classified'])} / {fm(h[0]['far_classified'])}; {fm(h[2]['near_classified'])} / {fm(h[2]['far_classified'])}")
    a('ride: near / far worker detected (lasting alarm) at 1x', f"{fm(h[1]['near_detected'])} / {fm(h[1]['far_detected'])}")
    a('ride: workers first row (any confidence), near / far', ' / '.join(fm(r['things'][w]['clean'].get('first_row_m')) for w in ('person_near', 'person_far')))
    t = r['things'].get('tripod', {}); d = t.get('detection', {})
    a('ride: tripod lasting alarm at 0.30 / at 1x; classes of its row', f"{fm(d.get('0.30', {}).get('detected_m'))} / {fm(d.get('1x', {}).get('detected_m'))}; {t.get('clean', {}).get('classes', {})}")
    f3, f5, fa = r['false_alarms']['0.3'], r['false_alarms']['0.5'], r['false_alarms']['all rows']
    a('ride: false alarms at 0.30: events, s per min (nothing / switches / infrastructure s)', f"{f3['all']['events']}, {f3['all']['s_per_min']} ({f3['nothing']['seconds']} / {f3['switches']['seconds']} / {f3['infrastructure']['seconds']})")
    a('ride: false alarms at 0.50: events, s per min', f"{f5['all']['events']}, {f5['all']['s_per_min']}")
    a('ride: rows on no hazard, every row: events, s per min', f"{fa['all']['events']}, {fa['all']['s_per_min']}")
    pl = r['places']; g = lambda n: (lambda p: 'no row' if not p.get('rows') else f"{p['rows']} rows, {p['alarm_rows']} alarm {p['alarm_classes'] or ''}, peak {p['peak']}")(pl.get(n, {}))
    for n in ('switch-2 echo', 'switch-1 echo', 'motor cover', 'switch region', 'nothing'): a(f'ride: {n}', g(n))
    c = r['several']; pn = c['person_on_non_person']
    a("ride: 'person' at alarm level on a non-person (pictures)", ', '.join(f"{k} {v['alarm_rows']}" for k, v in pn.items() if v['alarm_rows']) or 'none')
    a('ride: workers have separate rows (pictures of those with both in view)', f"{c['workers_separate_rows'][0]} / {c['workers_separate_rows'][1]}")
    cl = lambda w, k: r['things'][w]['clean'].get(k, '-')
    for k, lab in (('class_changes', 'class changes'), ('conf_jumps', 'confidence jumps over 0.2'), ('conf_drops', 'confidence drops of 0.1 or more'), ('largest_drop', 'largest confidence drop'), ('id_switches', 'id switches'), ('duplicate_pictures', 'pictures with two rows'), ('gaps_over_1s', 'gaps over 1 s')):
        a(f'clean: {lab}, near / far / tripod', ' / '.join(str(cl(w, k)) for w in ('person_near', 'person_far', 'tripod')))
    f = r['format']; s = r['sources']
    a('clean: rows; max per picture; classes used', f"{f['rows']}; {f['max_rows']}; {', '.join(f'{k} {v}' for k, v in f['classes'].items())}")
    a('clean: rows nearer than 28 m; beyond 1000 m', f"{f['nearer_than_28m']['rows']}; {f['beyond_1000m']['rows']}")
    a("clean: 'sources': camera named beyond 700 m; radar named without a track; values", f"{s['camera_named_beyond_700m']}; {s['radar_named_without_track']}; {f['sources']}")
    for lab in ('radar', 'competing echo', 'no radar'):
        x = S.get(lab)
        if not x: a(f'external, {lab}', 'not run'); continue
        p, o = x.get('persons'), x.get('objects')
        if p: a(f'external, {lab}: persons classified n/N, median m (detected)', f"{p['classified']}/{p['n']}, {p['classified_median_m']} ({p['detected']}/{p['n']}, {p['detected_median_m']})")
        if o: a(f'external, {lab}: objects alarmed n/N, median m; named right n/N; wrong names', f"{o['detected']}/{o['n']}, {o['detected_median_m']}; {o['classified']}/{o['n']}; {o['wrong_named']}")
        z = x['zones']; a(f"external, {lab}: false-alarm s per min all (plain / switch / parallel / crossing); wrong 'person' per min; wrong-range s per min", f"{z['all']['fa_s_per_min']} ({' / '.join(str(z.get(k, {}).get('fa_s_per_min', '-')) for k in ('plain', 'switch', 'parallel', 'crossing'))}); {z['all']['wrong_person_per_min']}; {z['all'].get('misplaced_s_per_min', '-')}")
        a(f"external, {lab}: lost within 200 m; rows naming a real thing switch / infrastructure", f"{(p or {}).get('lost_within_200m', 0) + (o or {}).get('lost_within_200m', 0)}; {x['infra_on_real']}")
    if X.get('things'):
        T = [t for t in X['things'] if t['cond'] == '']; a('external, radar: things with class changes >= 4; with id switches; with duplicates > 5 pictures', f"{sum(t['class_changes'] >= 4 for t in T)}; {sum(t['id_switches'] >= 1 for t in T)}; {sum(t['duplicate_pictures'] > 5 for t in T)} of {len(T)}")
    ca = E.get('causal'); a('rules: causal (prefix run identical)', 'not run' if not ca else f"{ca['identical']}/{ca['pictures']}")
    bad = [x['file'] for x in E.get('artefacts', []) if x.get('violation')]; a('rules: stores with ride / HELD samples; colour lines; ride-specific lines', f"{bad or 'none'}; {len(E.get('colour_lines', []))}; {len(E.get('ride_specific_lines', []))}")
    a('latency: summed median ms; critical path ms; machine', 'not run' if 'median' not in L else f"{L['median'].get('total')}; {L.get('critical_path_ms')}; {L.get('device')}, load {L.get('load_average', '?')}")
    n = {k: sum(1 for s_, _ in J['findings'] if s_ == k) for k in ('blocker', 'major', 'minor')}; a('findings: blocker / major / minor', f"{n['blocker']} / {n['major']} / {n['minor']}")
    pr = J.get('play_runs') or []; a('evaluation: play time (min), machine', '; '.join(f"{p['seconds'] / 60:.1f} min, {p['jobs']} proc on {p['cores']} cores, load {p['load_average']}" for p in pr) or '-')
    return out


if __name__ == '__main__':
    d = sys.argv[1]; names = sys.argv[2:]; T = {}
    for n in names:
        p = os.path.join(d, n, 'eval30.json')
        if os.path.exists(p): T[n] = dict(rows(json.load(open(p, encoding='utf-8'))))
    keys = []
    for n in T:
        for k in T[n]:
            if k not in keys: keys.append(k)
    print('| figure | ' + ' | '.join(T) + ' |'); print('|---' * (len(T) + 1) + '|')
    for k in keys: print(f'| {k} | ' + ' | '.join(T[n].get(k, '-').replace('|', '/') for n in T) + ' |')
