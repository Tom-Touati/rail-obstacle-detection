"""eval/causality_check.py's test for a v27 variant: rows up to a cut are the same whether the run stops there or goes on (ride, dev masks).
    python eval/v27_causality.py --parts v19,v20 --seg <mask folder of the ride> --memo <dir>"""
import argparse, csv, os, subprocess, sys
PKG = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--parts', required=True); ap.add_argument('--seg', required=True); ap.add_argument('--memo', required=True); a = ap.parse_args()
    env = dict(os.environ, PERCEPTION_DEV='1', PERCEPTION_SEG='cache:' + a.seg, V27_PARTS=a.parts, V27_SOLUTION=os.path.join(PKG, 'solution_v27'), V27_MEMO=a.memo); env.pop('V27_DEBUG', None)
    tag = a.parts.replace(',', '') or 'off'; os.makedirs(os.path.join(PKG, 'runs', 'v27'), exist_ok=True)

    def run(name, *x):
        p = os.path.join(PKG, 'runs', 'v27', f'causal_{tag}_{name}.csv')
        subprocess.run([sys.executable, os.path.join(PKG, 'inject.py'), '--solution', os.path.join(PKG, 'eval', 'v27_wrap.py'), '--out', p, *x], env=env, check=True, capture_output=True)
        return list(csv.DictReader(open(p, encoding='utf-8')))
    full = run('full'); t0 = int(next(csv.DictReader(open(os.path.join(PKG, 'frames.csv'), encoding='utf-8')))['time_ms']); ok = True
    for c in (90, 110, 130, 150):
        cut = t0 + c * 1000; A = [r for r in full if int(r['time_ms']) <= cut]; B = run(f'cut{c}', '--end-ms', str(cut)); B = [r for r in B if int(r['time_ms']) <= cut]
        ok &= A == B; print(f'cut at {c} s: {len(A)} rows in the full run up to the cut, {len(B)} in the truncated run: {"IDENTICAL" if A == B else "DIFFERENT"}', flush=True)
    print(f'parts {a.parts or "(none)"}: CAUSALITY CHECK', 'PASSED' if ok else 'FAILED')


if __name__ == '__main__':
    main()
