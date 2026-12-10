"""Apply the pre-registered pass / fail criteria of eval/out/turnout_prereg.md (sections 5-7); adapted from eval/blob_study_score.py (sections 6-7) to a candidate (cand) against v16.
Adapted from eval/blob_study_score.py: R1 <= v16, R5 <= v16, S2 <= v16 + 10 s, plus T1-T3 (from blob_study_transfer.json) and M1 (timing).

    python eval/blob_study_score.py --ride-v16 <own_eval summary.json> --ride-v21 <summary.json>
                                   --suite <dir with v16__<pkg>/summary.json and v21__<pkg>/summary.json>
                                   [--causality <file with the causality_check.py output>] [--out eval/out/cue_refit_results.md]
Suite definitions are eval/suite_table.py's (per_label, REAL).
"""
import argparse, glob, json, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from suite_table import per_label, REAL  # noqa: E402

BANDS = ('0-100', '100-200', '200-400')
ALL_BANDS = ('0-100', '100-200', '200-400', '400-700', '700+')


def ride_metrics(d):
    o = d['objects']; fa = d['false_alarms']
    m = dict(fa_frames=fa['conf>=0.3']['frames_with_false_alarm'], fa_s=fa['conf>=0.3']['seconds_under_false_alarm'],
             wrong_person=fa['conf>=0']['person_rows_not_on_person'],
             auc=(d.get('confidence_auc_hazard_vs_other') or {}).get('auc'))
    for k in ('person_far', 'person_near', 'tripod'):
        c3 = o[k]['conf>=0.3']; c0 = o[k]['conf>=0']
        m[k] = dict(alarm=c3['any_class'].get('first_sustained_range_m') or 0.0,
                    label=(c3.get('as_person', {}).get('first_sustained_range_m') or 0.0) if k != 'tripod' else None,
                    label_any_conf=(c0.get('as_person', {}).get('first_detection_range_m') or 0.0) if k != 'tripod' else None,
                    det_any_conf=c0['any_class'].get('first_detection_range_m') or 0.0,
                    cov={b: c3['any_class']['coverage_by_band'][b]['share'] if c3['any_class']['coverage_by_band'][b]['n_frames'] else None
                         for b in ALL_BANDS})
    return m


def suite_metrics(d, pkg):
    real = REAL if not pkg.startswith('ride') else set()
    L = {k: per_label(o) for k, o in d['objects'].items() if o.get('hazard') and per_label(o)['near'] and k not in real}
    pe = [v['person'] or 0 for v in L.values() if v['cls'] == 'person']
    cv = [v['cov'] for v in L.values() if v['cov'] is not None]
    return dict(alarmed=sum(v['alarm'] is not None for v in L.values()), n=len(L),
                person=(sum(pe) / len(pe)) if pe else None, cov=(sum(cv) / len(cv)) if cv else None,
                fa=d['false_alarms'].get('conf>=0.3', {}).get('seconds_under_false_alarm') or 0.0)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--ride-v16', required=True); ap.add_argument('--ride-v21', required=True, help='candidate summary.json')
    ap.add_argument('--suite', required=True); ap.add_argument('--cand', default='cand'); ap.add_argument('--transfer', help='json list of extra criteria dicts {id,text,value,pass} (TD1-TD3, SY1-SY4, F1)'); ap.add_argument('--run-json', nargs=2, help='v16 and candidate .run.json (timing)'); ap.add_argument('--causality')
    ap.add_argument('--out', default=os.path.join(os.path.dirname(__file__), 'out', 'turnout_results.md'))
    a = ap.parse_args()
    r16 = ride_metrics(json.load(open(a.ride_v16, encoding='utf-8'))); r21 = ride_metrics(json.load(open(a.ride_v21, encoding='utf-8')))
    crit = []   # (id, description, v16, v21, pass)
    crit.append(('R1', 'alarm false-alarm frames (ride)', r16['fa_frames'], r21['fa_frames'], r21['fa_frames'] <= r16['fa_frames']))
    for k in ('person_far', 'person_near'):
        crit.append(('R2', f'{k} first alarm m', r16[k]['alarm'], r21[k]['alarm'], r21[k]['alarm'] >= r16[k]['alarm'] - 25))
    for k in ('person_far', 'person_near'):
        crit.append(('R3', f'{k} first person label m (>= 0.3)', r16[k]['label'], r21[k]['label'], r21[k]['label'] >= r16[k]['label'] - 25))
    for k in ('person_near', 'person_far', 'tripod'):
        for b in BANDS:
            x, y = r16[k]['cov'][b], r21[k]['cov'][b]
            if x is None:
                continue
            if y is None:
                crit.append(('R4', f'{k} coverage {b} m', round(x, 3), 'no frames', False)); continue
            crit.append(('R4', f'{k} coverage {b} m', round(x, 3), round(y, 3), y >= x - 0.05))
    crit.append(('R5', 'wrong person rows (ride)', r16['wrong_person'], r21['wrong_person'], r21['wrong_person'] <= r16['wrong_person']))

    pk = {}
    for f in glob.glob(os.path.join(a.suite, '*__*', 'summary.json')):
        sol, pkg = os.path.basename(os.path.dirname(f)).split('__', 1)
        pk.setdefault(pkg, {})[sol] = suite_metrics(json.load(open(f, encoding='utf-8')), pkg)
    both = sorted(p for p, v in pk.items() if 'v16' in v and a.cand in v)
    missing = sorted(p for p, v in pk.items() if 'v16' in v and a.cand not in v)
    agg = {}
    for s in ('v16', a.cand):
        X = [pk[p][s] for p in both]
        pe = [x['person'] for x in X if x['person'] is not None]; cv = [x['cov'] for x in X if x['cov'] is not None]
        agg[s] = dict(alarmed=sum(x['alarmed'] for x in X), n=sum(x['n'] for x in X), fa=sum(x['fa'] for x in X),
                      person=sum(pe) / len(pe) if pe else 0.0, cov=sum(cv) / len(cv) if cv else 0.0)
    g, h = agg['v16'], agg[a.cand]
    crit.append(('S1', f'suite hazards alarmed (of {g["n"]})', g['alarmed'], h['alarmed'], h['alarmed'] >= g['alarmed'] - 2))
    crit.append(('S2', 'suite seconds under alarm false alarm (sum)', round(g['fa'], 1), round(h['fa'], 1), h['fa'] <= g['fa'] + 10.0))
    crit.append(('S3', 'suite mean person m', round(g['person'], 1), round(h['person'], 1), h['person'] >= g['person'] - 25))
    crit.append(('S4', 'suite mean coverage 0-400 m', round(g['cov'], 3), round(h['cov'], 3), h['cov'] >= g['cov'] - 0.03))
    if a.causality:
        txt = open(a.causality, encoding='utf-8').read()
        crit.append(('C1', 'causality_check.py', '-', 'PASSED' if 'CAUSALITY CHECK PASSED' in txt else 'FAILED', 'CAUSALITY CHECK PASSED' in txt))
    else:
        crit.append(('C1', 'causality_check.py', '-', 'not run', False))
    crit.append(('S0', 'suite complete (83 packages with both versions)', 83, len(both), len(both) == 83 and not missing))
    if a.transfer:
        for e in json.load(open(a.transfer, encoding='utf-8')):
            crit.insert(0, (e['id'], e['text'], e.get('ref', '-'), e['value'], bool(e['pass'])))
    if a.run_json:
        m16, mc = [json.load(open(p, encoding='utf-8'))['on_frame_ms']['median'] for p in a.run_json]
        crit.append(('M1', 'median on_frame ms (cand - v16 <= 5)', m16, mc, mc - m16 <= 5.0))
    ok = all(c[4] for c in crit)
    L = ['# Turnout study: candidate against v16, pre-registered criteria', '',
         'Protocol: `eval/out/turnout_prereg.md` (frozen) and `eval/out/turnout_amendments.md`. Generated by '
         '`eval/turnout_score.py`. Alarm = confidence >= 0.3; ranges are own_eval first SUSTAINED ranges (a miss = 0 m).', '',
         f'**Verdict: {"PASS" if ok else "FAIL"}**' + ('' if ok else ' (failed: ' + ', '.join(sorted({c[0] for c in crit if not c[4]})) + ')'), '',
         '| criterion | measure | v16 | candidate | pass |', '|---|---|---|---|---|']
    for c in crit:
        L.append(f'| {c[0]} | {c[1]} | {c[2]} | {c[3]} | {"yes" if c[4] else "**no**"} |')
    L += ['', f'Suite: {len(both)} packages with both versions' + (f'; missing cand: {", ".join(missing)}' if missing else '') + '.', '',
          '## Reported, not judged (ride)', '',
          f"- AUC hazard vs other rows: v16 {r16['auc']}, cand {r21['auc']}; seconds under alarm false alarm: v16 {r16['fa_s']}, cand {r21['fa_s']}"]
    for k in ('person_far', 'person_near', 'tripod'):
        L.append(f"- {k}: first detection any confidence v16 {r16[k]['det_any_conf']} / cand {r21[k]['det_any_conf']} m"
                 + (f"; first person label any confidence v16 {r16[k]['label_any_conf']} / cand {r21[k]['label_any_conf']} m" if k != 'tripod' else '')
                 + '; coverage >= 0.3 400-700 / 700+: v16 ' + ' / '.join(str(r16[k]['cov'][b]) for b in ('400-700', '700+'))
                 + ', cand ' + ' / '.join(str(r21[k]['cov'][b]) for b in ('400-700', '700+')))
    L += ['', '## Per suite package (v16 -> cand)', '', '| package | hazards alarmed | mean person m | cov 0-400 | FA s |', '|---|---|---|---|---|']
    fmt = lambda x, p=0: '-' if x is None else (f'{x:.{p}f}' if isinstance(x, float) else str(x))
    for p in both:
        x, y = pk[p]['v16'], pk[p][a.cand]
        flag = '' if (x['alarmed'], round(x['fa'], 1)) == (y['alarmed'], round(y['fa'], 1)) and abs((x['person'] or 0) - (y['person'] or 0)) < 1 else ' *'
        L.append(f"| {p}{flag} | {x['alarmed']}/{x['n']} -> {y['alarmed']}/{y['n']} | {fmt(x['person'])} -> {fmt(y['person'])} | "
                 f"{fmt(x['cov'], 2)} -> {fmt(y['cov'], 2)} | {fmt(x['fa'], 1)} -> {fmt(y['fa'], 1)} |")
    L.append('\n`*` = alarmed count, FA seconds or mean person range changed.')
    open(a.out, 'w', encoding='utf-8').write('\n'.join(L) + '\n')
    print('\n'.join(L))


if __name__ == '__main__':
    main()
