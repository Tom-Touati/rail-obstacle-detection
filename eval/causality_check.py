"""Causality test (audit M5): rows for frames up to a cut time must be identical whether the run stops at the cut
(inject.py --end-ms) or continues to the end. Uses the dev segmentation cache.
    python eval/causality_check.py [--cut-s 100]"""
import argparse, csv, os, subprocess, sys
PKG = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
def rows(p, upto):
    return [r for r in csv.DictReader(open(p)) if int(r['time_ms']) <= upto]
def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--cut-s', type=float, nargs='*', default=[90.0, 110.0, 130.0, 150.0]); a = ap.parse_args()
    env = dict(os.environ, PERCEPTION_DEV='1', PERCEPTION_SEG='cache:' + os.path.join(os.environ.get('PACKAGE_DIR', PKG), 'tools', 'rails', 'seg_m2f'))
    sol = os.path.join(os.environ.get('SOLUTION_DIR', os.path.join(PKG, 'solution')), 'perception.py')
    full = os.path.join(PKG, 'runs', 'causal_full.csv')
    subprocess.run([sys.executable, os.path.join(PKG, 'inject.py'), '--solution', sol, '--package', os.environ.get('PACKAGE_DIR', PKG), '--out', full], env=env, check=True, capture_output=True)
    t0 = int(next(csv.DictReader(open(os.path.join(os.environ.get('PACKAGE_DIR', PKG), 'frames.csv'))))['time_ms'])
    ok = True
    for c in a.cut_s:
        cut = t0 + int(c * 1000)
        part = os.path.join(PKG, 'runs', f'causal_cut{int(c)}.csv')
        subprocess.run([sys.executable, os.path.join(PKG, 'inject.py'), '--solution', sol, '--package', os.environ.get('PACKAGE_DIR', PKG), '--out', part, '--end-ms', str(cut)],
                       env=env, check=True, capture_output=True)
        A, B = rows(full, cut), rows(part, cut)
        same = A == B
        ok &= same
        print(f'cut at {c:.0f} s: {len(A)} rows in the full run up to the cut, {len(B)} in the truncated run: {"IDENTICAL" if same else "DIFFERENT"}')
    print('CAUSALITY CHECK', 'PASSED' if ok else 'FAILED')
if __name__ == '__main__':
    main()
