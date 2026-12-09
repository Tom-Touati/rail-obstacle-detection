"""Known answers for eval/own_eval.py on a hand-made 12-frame case (real ride frame times, so the odometer is real)."""
import csv, json, os, subprocess, sys
import numpy as np
from _util import ROOT, SCRATCH, path_of, check

S_P, S_N = 1000.0, 1300.0          # labelled person (hazard) and turnout (non-hazard), odometer metres


def _setup():
    d = os.path.join(SCRATCH, 'own_eval_case'); os.makedirs(d, exist_ok=True)
    fr = list(csv.DictReader(open(os.path.join(ROOT, 'frames.csv'))))[300:312]
    sys.path.insert(0, os.path.join(ROOT, 'tools', 'dashboard'))
    from build_data import load_ins
    ins = load_ins()[0]
    tr = [S_P - float(np.interp(int(f['time_ms']), np.array(ins['t'], float), np.array(ins['odo'])))for f in fr]
    g = lambda z: max(5.0, 0.03 * z)
    with open(os.path.join(d, 'frames.csv'), 'w', newline='') as f:
        w = csv.writer(f); w.writerow(['index', 'time_ms', 'file']); w.writerows([[x['index'], x['time_ms'], x['file']] for x in fr])
    json.dump({'objects': [dict(name='P', s_label_m=S_P, **{'class': 'person'}, hazard=True),
                           dict(name='N', s_label_m=S_N, **{'class': 'turnout'}, hazard=False)]},
              open(os.path.join(d, 'labels.json'), 'w'))
    rows = [(0, 'z', tr[0] + 1.01 * g(tr[0]), 0.6)]                      # just outside the gate: matches nothing
    rows += [(k, 'a', tr[k], 0.6) for k in (1, 2, 3, 4)]                   # f5-f9 missed: gap 1.2 s
    rows += [(10, 'b', tr[10] + 0.99 * g(tr[10]), 0.6)]                    # just inside the gate; id a -> b
    rows += [(11, 'b', tr[11], 0.6), (11, 'c', tr[11] + 1.0, 0.5)]         # two rows on P in one frame
    with open(os.path.join(d, 'results.csv'), 'w', newline='') as f:
        w = csv.writer(f); w.writerow(['time_ms', 'object_id', 'class', 'range_m', 'lateral_m', 'confidence', 'sources'])
        for k, oid, r, c in rows:
            w.writerow([fr[k]['time_ms'], oid, 'person', repr(r), '', c, 'radar'])
    return d, tr


def _run(d, fixed):
    tag = os.path.join(d, 'out_fixed' if fixed else 'out_legacy')
    cmd = [sys.executable, path_of('own_eval'), os.path.join(d, 'results.csv'), '--tag', tag, '--labels', os.path.join(d, 'labels.json'),
           '--frames-csv', os.path.join(d, 'frames.csv')] + (['--fixed-sustained'] if fixed else [])
    r = subprocess.run(cmd, capture_output=True, text=True)
    check(r.returncode == 0, 'own_eval failed: ' + r.stderr[-500:])
    return json.load(open(os.path.join(tag, 'summary.json'), encoding='utf-8'))


def test_own_eval_known_answers():
    d, tr = _setup()
    for fixed in (False, True):
        S = _run(d, fixed)
        o = S['objects']['P']['conf>=0']['any_class']
        check(o['first_detection_range_m'] == round(tr[1], 1), f"first detection {o['first_detection_range_m']} != {tr[1]:.1f} (f0 row is outside the gate)")
        want = round(tr[1] if fixed else tr[0], 1)          # window f0-f4 has 4 hits; f0 itself is a miss
        check(o['first_sustained_range_m'] == want, f"first sustained ({'fixed' if fixed else 'legacy'}) {o['first_sustained_range_m']} != {want}")
        check(o['continuity']['matched'] == 6, f"matched frames {o['continuity']['matched']} != 6")
        check(o['continuity']['gaps_over_1s'] == 1, f"gaps over 1 s {o['continuity']['gaps_over_1s']} != 1")
        check(o['id_switches'] == 1 and o['ids'] == ['a', 'b'], f"id switches {o['id_switches']} ids {o['ids']}")
        check(o['duplicate_frames'] == 1, f"duplicate frames {o['duplicate_frames']} != 1")
        fa = S['false_alarms']['conf>=0']
        check(fa['frames_with_false_alarm'] == 1 and fa['episodes'] == 1, f"false alarms {fa['frames_with_false_alarm']} frames {fa['episodes']} episodes != 1/1")
        check(S['objects']['P']['conf>=0.5']['any_class']['duplicate_frames'] == 1, 'duplicate at conf >= 0.5 (c has 0.5)')
