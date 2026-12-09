"""Regression and causality of the submitted solution on the 30 s debugging window (CLAUDE.md), dev segmentation cache.
The reference rows tests/reference/v16_window.csv were made from v16 when the suite was built; an intended change of
the solution must update the reference on purpose (with a DECISIONS.md note), never silently."""
import csv, os, subprocess, sys
from _util import ROOT, SCRATCH, check

START, END = 1791375250000, 1791375280000
MID = (START + END) // 2
REF = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'reference', 'v16_window.csv')


def run_window(out, end=END, sol=os.path.join(ROOT, 'solution', 'perception.py')):
    env = dict(os.environ, PERCEPTION_DEV='1', PERCEPTION_SEG='cache:' + os.path.join(ROOT, 'tools', 'rails', 'seg_m2f'))
    env.pop('PERCEPTION_OVERRIDE', None)
    r = subprocess.run([sys.executable, os.path.join(ROOT, 'inject.py'), '--solution', sol, '--out', out,
                        '--start-ms', str(START), '--end-ms', str(end)], env=env, capture_output=True, text=True)
    check(r.returncode == 0, 'inject.py failed: ' + r.stderr[-500:])
    return list(csv.DictReader(open(out, newline='', encoding='utf-8')))


def test_window_matches_reference_and_is_causal():
    os.makedirs(SCRATCH, exist_ok=True)
    full = run_window(os.path.join(SCRATCH, 'window.csv'))
    ref = list(csv.DictReader(open(REF, newline='', encoding='utf-8')))
    check(len(full) > 0, 'no rows in the window')
    check(full == ref, f'window rows differ from the stored v16 reference ({len(full)} vs {len(ref)} rows)')
    cut = run_window(os.path.join(SCRATCH, 'window_cut.csv'), end=MID)
    pre = [r for r in full if int(r['time_ms']) <= MID]
    check(cut == pre, f'causality: rows up to the cut differ ({len(cut)} vs {len(pre)})')
