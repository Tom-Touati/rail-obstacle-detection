"""Map-penalty side-effect test (cases and pass marks P1-P3 pre-registered in eval/out/map_penalty_side_effect.md).
Committed copy of the original driver runs/map_penalty/run.py, parameterised by the solution directory. Builds packages
and solution variants under runs/map_penalty_<tag>/, runs inject.py + a debug replay for each case (dev segmentation
cache, CPU), summarises the injected track r90, and checks P1-P3 against a baseline summary (b-* cases).
    python eval/map_penalty_test.py [--solution-dir solution] [--tag v16] build
    python eval/map_penalty_test.py --solution-dir solution_v18 --tag v18 run [case ...]
    python eval/map_penalty_test.py --solution-dir solution_v18 --tag v18 summary
    python eval/map_penalty_test.py --tag v18 marks [--baseline runs/map_penalty/summary.json]
The solution directory can also be given by env SOLUTION_DIR (default solution/). The tag defaults to the directory name.
"""
import argparse, csv, json, os, shutil, subprocess, sys
import numpy as np
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_ap = argparse.ArgumentParser()
_ap.add_argument('--solution-dir', default=os.environ.get('SOLUTION_DIR', 'solution'))
_ap.add_argument('--tag', default=None)
_ap.add_argument('--baseline', default=os.path.join(ROOT, 'runs', 'map_penalty', 'summary.json'))
_ap.add_argument('cmd', choices=['build', 'run', 'summary', 'marks'])
_ap.add_argument('cases', nargs='*')
ARGS = _ap.parse_args()
SOL = os.path.abspath(os.path.join(ROOT, ARGS.solution_dir) if not os.path.isabs(ARGS.solution_dir) else ARGS.solution_dir)
TAG = ARGS.tag or os.path.basename(SOL.rstrip('/\\'))
HERE = os.path.join(ROOT, 'runs', 'map_penalty_' + TAG)
sys.path.insert(0, os.path.join(ROOT, 'tools', 'dashboard'))
from build_data import load_ins  # noqa: E402  (same odometer as the labels and own_eval)

INS, _, _, _ = load_ins()
T, ODO = np.array(INS['t'], float), np.array(INS['odo'], float)
LAT, LON = np.array(INS['lat'], float), np.array(INS['lon'], float)
odo = lambda t: float(np.interp(t, T, ODO))
BRIDGE = 1096.3
POS = {'B': BRIDGE, 'Cm': BRIDGE - 50, 'Cp': BRIDGE + 50, 'F600': 600.0, 'F800': 800.0}
SEG = os.path.join(ROOT, 'tools', 'rails', 'seg_m2f')

# case -> (position key or None, donor or None, solution variant, override)
CASES = {'ref': (None, None, 'map', None), 'ref-nomap': (None, None, 'nomap', None)}
for d in ('T2', 'T0'):
    for k in ('B', 'Cm', 'Cp'):
        CASES[f'a-{k}-{d}'] = (k, d, 'map', None)
        CASES[f'b-{k}-{d}'] = (k, d, 'nomap', None)
    CASES[f'b-B-llr0-{d}'] = ('B', d, 'map', {'INFRA_LLR': 0})
    for k in ('F600', 'F800'):
        CASES[f'a-{k}-{d}'] = (k, d, 'fakemap', None)
        CASES[f'b-{k}-{d}'] = (k, d, 'map', None)


def sol_dir(variant):
    return SOL if variant == 'map' else os.path.join(HERE, 'sol_' + variant)


def build_solutions():
    for v in ('nomap', 'fakemap'):
        dst = sol_dir(v)
        if os.path.exists(dst):
            shutil.rmtree(dst)
        shutil.copytree(SOL, dst, ignore=shutil.ignore_patterns('__pycache__'))
        m = json.load(open(os.path.join(dst, 'osm_infra.json'), encoding='utf-8'))
        if v == 'nomap':
            m['features'] = []
        else:
            for s in (600.0, 800.0):
                t = float(np.interp(s, ODO, T))
                m['features'].append(dict(kind='bridge', osm_id=-int(s), tags={'note': f'fictitious, odometer {s:.0f} m'},
                                          lat=float(np.interp(t, T, LAT)), lon=float(np.interp(t, T, LON))))
        json.dump(m, open(os.path.join(dst, 'osm_infra.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


def donor_pattern(R, tid):
    D = []
    for rep in R:
        for d in rep['detections']:
            if d['track_id'] == tid:
                D.append((rep['time_ms'], d))
    meas = [d for t, d in D if d['last_update_time_ms'] == t]
    s0 = np.median([d['range_m'] + odo(d['last_update_time_ms']) for d in meas])
    res = {d['last_update_time_ms']: d['range_m'] + odo(d['last_update_time_ms']) - s0 for d in meas}
    first_range = D[0][1]['range_m']
    return D, res, first_range


def make_radar(S, donor):
    R = json.load(open(os.path.join(ROOT, 'radar.json')))
    D, res, r_first = donor_pattern(R, int(donor[1:]))
    # start where S is at the donor's first-detection range (or at the first report)
    i0 = 0
    for i, rep in enumerate(R):
        if S - odo(rep['time_ms']) <= r_first:
            i0 = i
            break
    last = None
    for k, rep in enumerate(R[i0:]):
        t = rep['time_ms']
        t_o, d = D[k % len(D)]
        measured = d['last_update_time_ms'] == t_o
        if measured or last is None:
            rng = S - odo(t) + res.get(d['last_update_time_ms'], 0.0)
            if rng < 0:
                break
            last = dict(track_id=90, range_m=round(rng, 2), rcs_dbsm=d['rcs_dbsm'], detected_count=d['detected_count'],
                        track_age_s=d['track_age_s'], last_update_time_ms=t)
        rep['detections'].append(dict(last))
    return R


def build_package(case):
    pos, donor, _, _ = CASES[case]
    pk = os.path.join(HERE, 'pk', case)
    os.makedirs(pk, exist_ok=True)
    for f in ('frames.csv', 'ins.csv'):
        shutil.copy(os.path.join(ROOT, f), pk)
    if not os.path.exists(os.path.join(pk, 'frames')):
        subprocess.run(['cmd', '/c', 'mklink', '/J', os.path.join(pk, 'frames'), os.path.join(ROOT, 'frames')], capture_output=True)
    R = make_radar(POS[pos], donor) if pos else json.load(open(os.path.join(ROOT, 'radar.json')))
    json.dump(R, open(os.path.join(pk, 'radar.json'), 'w'))


def run_case(case):
    pos, donor, variant, ov = CASES[case]
    pk = os.path.join(HERE, 'pk', case)
    env = dict(os.environ, PERCEPTION_DEV='1', PERCEPTION_SEG='cache:' + SEG)
    env.pop('PERCEPTION_OVERRIDE', None)
    if ov:
        env['PERCEPTION_OVERRIDE'] = json.dumps(ov)
    res = os.path.join(HERE, 'out', case + '.csv')
    os.makedirs(os.path.dirname(res), exist_ok=True)
    r = subprocess.run([sys.executable, os.path.join(ROOT, 'inject.py'), '--solution', os.path.join(sol_dir(variant), 'perception.py'),
                        '--package', pk, '--out', res], env=env, capture_output=True, text=True)
    if r.returncode:
        return case + ' INJECT FAIL ' + r.stderr[-800:]
    r = subprocess.run([sys.executable, os.path.join(ROOT, 'eval', 'run_debug.py'), '--tag', f'map_penalty_{TAG}/out/{case}',
                        '--package', pk, '--solution-dir', sol_dir(variant)], env=env, capture_output=True, text=True)
    if r.returncode:
        return case + ' DEBUG FAIL ' + r.stderr[-800:]
    r = subprocess.run([sys.executable, os.path.join(ROOT, 'eval', 'own_eval.py'), res, '--solution-dir', sol_dir(variant), '--tag', f'../../runs/map_penalty_{TAG}/own_eval/{case}'],
                       capture_output=True, text=True)
    if r.returncode:
        return case + ' EVAL FAIL ' + r.stderr[-800:]
    return case + ' ok'


BANDS = [(0, 100), (100, 200), (200, 400), (400, 700), (700, 1e9)]


def r90_stats(case):
    pos, donor, _, _ = CASES[case]
    S = POS[pos]
    rows = {}
    for row in csv.DictReader(open(os.path.join(HERE, 'out', case + '.csv'))):
        if row['object_id'] == 'r90':
            rows[int(row['time_ms'])] = float(row['confidence'])
    dbg = json.load(open(os.path.join(HERE, 'out', case + '.debug.json')))
    trace = []   # (truth range, p, confirmed, known_infra, cam_lo, reported)
    for fr in dbg:
        for o in fr['objects']:
            if o['id'] == 'r90':
                Z = S - odo(fr['time_ms'])
                trace.append((Z, o['p'], o['confirmed'], o['known_infra'], o['cam_lo'], fr['time_ms'] in rows))
    rep = [x for x in trace if x[5]]
    conf = [x for x in trace if x[2]]
    alarm = [x for x in trace if x[5] and x[1] >= 0.3]
    band = []
    for lo, hi in BANDS:
        ps = [x[1] for x in conf if lo <= x[0] < hi]
        band.append(f'{np.median(ps):.2f}' if ps else '-')
    return dict(case=case, n_conf=len(conf), n_rows=len(rows), first_row=max((x[0] for x in rep), default=None),
                first_alarm=max((x[0] for x in alarm), default=None), n_alarm=len(alarm), pmax=max((x[1] for x in conf), default=0.0),
                known=sum(1 for x in conf if x[3]), band=band, camlo_max=max((x[4] for x in conf), default=0.0),
                trace=trace)


def ride_objects(case):
    S_ = json.load(open(os.path.join(HERE, 'own_eval', case, 'summary.json'), encoding='utf-8'))
    o = S_['objects']
    g = lambda n: (o.get(n, {}).get('conf>=0.3', {}).get('any_class', {}) or {}).get('first_detection_range_m')
    fa = S_['false_alarms']
    return dict(near=g('person_near'), far=g('person_far'), tripod=g('tripod'),
                fa03=fa.get('conf>=0.3', {}).get('seconds_under_false_alarm'), fa0=fa.get('conf>=0', {}).get('seconds_under_false_alarm'))


def summary():
    f = lambda x: '-' if x is None else f'{x:.0f}'
    L = ['| case | frames confirmed | frames with row | first row m | first alarm m | frames >= 0.3 | max p | known_infra frames | median p by band 0-100/100-200/200-400/400-700/700+ | max cam_lo |',
         '|---|---|---|---|---|---|---|---|---|---|']
    out = {}
    for c in CASES:
        if CASES[c][0] is None or not os.path.exists(os.path.join(HERE, 'out', c + '.debug.json')):
            continue
        s = r90_stats(c); out[c] = {k: v for k, v in s.items() if k != 'trace'}
        L.append(f"| {c} | {s['n_conf']} | {s['n_rows']} | {f(s['first_row'])} | {f(s['first_alarm'])} | {s['n_alarm']} | {s['pmax']:.2f} | {s['known']} | {' / '.join(s['band'])} | {s['camlo_max']:.2f} |")
    L += ['', '| case | near person first alarm m | far person | tripod | FA s >= 0.3 | FA s all rows |', '|---|---|---|---|---|---|']
    for c in CASES:
        if os.path.exists(os.path.join(HERE, 'own_eval', c, 'summary.json')):
            r = ride_objects(c); out.setdefault(c, {})['ride'] = r
            L.append(f"| {c} | {f(r['near'])} | {f(r['far'])} | {f(r['tripod'])} | {r['fa03']} | {r['fa0']} |")
    open(os.path.join(HERE, 'summary.md'), 'w', encoding='utf-8').write('\n'.join(L) + '\n')
    json.dump(out, open(os.path.join(HERE, 'summary.json'), 'w', encoding='utf-8'), indent=1)
    print('\n'.join(L))


def r90_frames(path):
    """time_ms of the frames in which the injected object r90 has a row in a results CSV."""
    return {int(r['time_ms']) for r in csv.DictReader(open(path)) if r['object_id'] == 'r90'}


def marks():
    """P1-P3 exactly as pre-registered: a-* cases of this tag against the b-* cases of the baseline summary."""
    B = json.load(open(ARGS.baseline, encoding='utf-8'))
    A = json.load(open(os.path.join(HERE, 'summary.json'), encoding='utf-8'))
    L = ['| mark | case | this run | baseline (b-*) | pass |', '|---|---|---|---|---|']
    ok_all = {'P1': True, 'P2': True, 'P3': True}
    for d in ('T2', 'T0'):
        for k in ('B', 'F600', 'F800'):
            a, b = A.get(f'a-{k}-{d}'), B.get(f'b-{k}-{d}')
            if a is None or b is None:
                L.append(f'| P1/P2 | a-{k}-{d} | missing | | FAIL |'); ok_all['P1'] = ok_all['P2'] = False; continue
            # P1 as pre-registered: r90 has a row in >= 90 % of the frames in which the baseline's r90 has a row
            # (frame-set overlap on time_ms, not a row-count ratio)
            fa = r90_frames(os.path.join(HERE, 'out', f'a-{k}-{d}.csv'))
            fb = r90_frames(os.path.join(os.path.dirname(os.path.abspath(ARGS.baseline)), 'out', f'b-{k}-{d}.csv'))
            n_ov = len(fa & fb)
            p1 = len(fb) > 0 and n_ov >= 0.9 * len(fb)
            p2 = a['first_row'] is not None and b['first_row'] is not None and a['first_row'] >= 0.9 * b['first_row']
            ok_all['P1'] &= p1; ok_all['P2'] &= p2
            L.append(f"| P1 baseline row frames also with a row | a-{k}-{d} | {n_ov} (rows {len(fa)}) | {len(fb)} ({100 * n_ov / max(len(fb), 1):.0f} %) | {'PASS' if p1 else 'FAIL'} |")
            fr = lambda x: '-' if x is None else f'{x:.0f}'
            L.append(f"| P2 first row m | a-{k}-{d} | {fr(a['first_row'])} | {fr(b['first_row'])} | {'PASS' if p2 else 'FAIL'} |")
        for k in ('Cm', 'Cp'):
            a, b = A.get(f'a-{k}-{d}'), B.get(f'b-{k}-{d}')
            if a is None or b is None:
                L.append(f'| P3 | a-{k}-{d} | missing | | FAIL |'); ok_all['P3'] = False; continue
            p3 = abs(a['n_rows'] - b['n_rows']) <= 0.02 * b['n_rows'] and a['known'] == 0
            ok_all['P3'] &= p3
            L.append(f"| P3 rows / known_infra | a-{k}-{d} | {a['n_rows']} / {a['known']} | {b['n_rows']} | {'PASS' if p3 else 'FAIL'} |")
    L.append('')
    L.append('Overall: ' + ', '.join(f"{m} {'PASS' if v else 'FAIL'}" for m, v in ok_all.items()))
    open(os.path.join(HERE, 'marks.md'), 'w', encoding='utf-8').write('\n'.join(L) + '\n')
    print('\n'.join(L))


if __name__ == '__main__':
    cmd = ARGS.cmd
    if cmd == 'build':
        build_solutions()
        for c in CASES:
            build_package(c)
        print('built', len(CASES))
    elif cmd == 'run':
        cs = ARGS.cases or list(CASES)
        with ThreadPoolExecutor(4) as ex:
            for m in ex.map(run_case, cs):
                print(m, flush=True)
    elif cmd == 'summary':
        summary()
    elif cmd == 'marks':
        marks()
