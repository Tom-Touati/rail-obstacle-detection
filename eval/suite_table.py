"""Summarise the robustness suite (eval/run_suite.py outputs eval/out/suite/<sol>__<pkg>/summary.json).

Per package and solution, over the hazard labels the package can see (first range of the label inside the package's
frames; real objects that stay beyond 700 m are skipped):
  alarm_m     first SUSTAINED range with matched rows at confidence >= 0.3 (any class; own_eval's definition)
  person_m    first sustained range matched as class person at >= 0.3 (person labels only)
  cov0-400    share of frames 0-400 m with a matched row at >= 0.3
  FA s        seconds with a row >= 0.3 on a non-hazard label or on nothing; AUC hazard vs other rows
    python eval/suite_table.py [eval/out/suite] > eval/out/suite_table.md
"""
import glob, json, os, sys
from collections import defaultdict

root = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith('--') else os.path.join(os.path.dirname(__file__), 'out', 'suite')
BANDS = ('0-100', '100-200', '200-400')
REAL = {'person_near', 'person_far', 'tripod', 'turnout_1', 'turnout_2'}   # real ride objects: scored only on ride packages


def per_label(o):
    c3 = o.get('conf>=0.3', {}); a = c3.get('any_class', {}); p = c3.get('as_person', {})
    cov = a.get('coverage_by_band', {})
    n = sum(cov.get(b, {}).get('n_frames', 0) for b in BANDS); m = sum(cov.get(b, {}).get('matched', 0) for b in BANDS)
    seen = sum(v.get('n_frames', 0) for v in a.get('coverage_by_band', {}).values()) or \
        sum(v.get('n_frames', 0) for v in o.get('conf>=0', {}).get('any_class', {}).get('coverage_by_band', {}).values())
    near = n > 0 or any(o.get('conf>=0', {}).get('any_class', {}).get('coverage_by_band', {}).get(b, {}).get('n_frames', 0)
                        for b in ('400-700',))
    return dict(alarm=a.get('first_sustained_range_m'), person=p.get('first_sustained_range_m') if o['class'] == 'person' else None,
                cov=(m / n) if n else None, near=near, cls=o['class'])


def main():
    rows = defaultdict(dict)
    for f in sorted(glob.glob(os.path.join(root, '*__*', 'summary.json'))):
        sol, pkg = os.path.basename(os.path.dirname(f)).split('__', 1)
        rows[pkg][sol] = json.load(open(f, encoding='utf-8'))
    sols = sorted({s for r in rows.values() for s in r})
    print('| package | sol | hazards alarmed (>=0.3) | mean alarm m | mean person m | cov 0-400 | FA s >=0.3 | AUC |')
    print('|---|---|---|---|---|---|---|---|')
    detail = []
    for pkg in sorted(rows, key=lambda k: (k.split('__')[0], '__' in k, k)):
        for sol in sols:
            d = rows[pkg].get(sol)
            if not d:
                continue
            real = REAL if not pkg.startswith('ride') else set()
            L = {k: per_label(o) for k, o in d['objects'].items() if o.get('hazard') and per_label(o)['near'] and k not in real}
            al = [v['alarm'] for v in L.values()]; pe = [v['person'] for v in L.values() if v['cls'] == 'person']
            cv = [v['cov'] for v in L.values() if v['cov'] is not None]
            fa = d['false_alarms'].get('conf>=0.3', {}).get('seconds_under_false_alarm')
            auc = (d.get('confidence_auc_hazard_vs_other') or {}).get('auc')
            mean = lambda xs: f'{sum(x or 0 for x in xs) / len(xs):.0f}' if xs else '-'
            print(f"| {pkg} | {sol} | {sum(a is not None for a in al)}/{len(al)} | {mean(al)} | {mean(pe)} | "
                  f"{(sum(cv) / len(cv)) if cv else float('nan'):.2f} | {fa} | {auc} |")
            detail.append((pkg, sol, {k: (v['alarm'], v['person'], None if v['cov'] is None else round(v['cov'], 2)) for k, v in L.items()}))
    print('\nPer hazard label: (first sustained alarm m at >=0.3, first sustained person m at >=0.3, coverage 0-400 m at >=0.3); a miss counts as 0 m in the means.\n')
    for pkg, sol, L in detail:
        print(f'- {pkg} {sol}: ' + '; '.join(f'{k} {v}' for k, v in L.items()))


def by_condition():
    """Compact view: per condition, the ride row and the mean over the synthetic scenes (F, G, A) for each solution."""
    rows = defaultdict(dict)
    for f in sorted(glob.glob(os.path.join(root, '*__*', 'summary.json'))):
        sol, pkg = os.path.basename(os.path.dirname(f)).split('__', 1)
        rows[pkg][sol] = json.load(open(f, encoding='utf-8'))
    conds = ['clean', 'overcast', 'glare', 'rain', 'dusk', 'blur_jpeg', 'night', 'fog', 'roll', 'yaw', 'pitch']
    sols = ['v15', 'v16']
    def stats(d, real_ok):
        L = {k: per_label(o) for k, o in d['objects'].items() if o.get('hazard') and per_label(o)['near'] and (real_ok or k not in REAL)}
        pe = [v['person'] or 0 for v in L.values() if v['cls'] == 'person']
        cv = [v['cov'] for v in L.values() if v['cov'] is not None]
        return (sum(pe) / len(pe) if pe else None, sum(cv) / len(cv) if cv else None,
                d['false_alarms'].get('conf>=0.3', {}).get('seconds_under_false_alarm') or 0.0)
    print('| condition | ride person m (v15 / v16) | ride cov 0-400 | ride FA s | scenes person m | scenes cov 0-400 | scenes FA s (sum) | scenes |')
    print('|---|---|---|---|---|---|---|---|')
    for c in conds:
        rp = 'ride' if c == 'clean' else f'ride__{c}'
        cells = []
        for key in ('person', 'cov', 'fa'):
            vals = []
            for sol in sols:
                d = rows.get(rp, {}).get(sol)
                st = stats(d, True) if d else None
                v = None if st is None else st[('person', 'cov', 'fa').index(key)]
                vals.append('-' if v is None else (f'{v:.0f}' if key != 'cov' else f'{v:.2f}'))
            cells.append(' / '.join(vals))
        sc = [p for p in ('scenF', 'scenG', 'scenA') if (p if c == 'clean' else f'{p}__{c}') in rows]
        sv = []
        for key in range(3):
            vals = []
            for sol in sols:
                xs = [stats(rows[p if c == 'clean' else f'{p}__{c}'][sol], False)[key] for p in sc
                      if sol in rows[p if c == 'clean' else f'{p}__{c}']]
                xs = [x for x in xs if x is not None]
                if not xs:
                    vals.append('-'); continue
                v = sum(xs) if key == 2 else sum(xs) / len(xs)
                vals.append(f'{v:.2f}' if key == 1 else f'{v:.0f}' if key == 0 else f'{v:.1f}')
            sv.append(' / '.join(vals))
        print(f"| {c} | {cells[0]} | {cells[1]} | {cells[2]} | {sv[0]} | {sv[1]} | {sv[2]} | {', '.join(sc)} |")


if __name__ == '__main__':
    by_condition() if '--by-condition' in sys.argv else main()
