"""Robustness-suite driver (GPU server). Two loops that can run at the same time:
    python eval/run_suite.py seg  <pkg_dir> ...    segment each package's frames (M2F, GPU) -> <pkg>/seg, then <pkg>/seg/.done
    python eval/run_suite.py eval <pkg_dir> ...    when <pkg>/seg/.done exists: run every solution through inject.py on the
                                                    package (dev cache = that segmentation) and score with own_eval.py
Solutions: SUITE_SOLUTIONS="v13=solution_v13,v15=solution" (folders relative to the repo root).
Outputs: runs/suite/<sol>__<pkg>.csv and eval/out/suite/<sol>__<pkg>/summary.json
"""
import json, os, subprocess, sys, time
PKG = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
SEG_SCRIPT = os.environ.get('SEG_SCRIPT', os.path.expanduser('~/rail_explore/segment_rails.py'))


def seg(pkgs):
    for p in pkgs:
        done = os.path.join(p, 'seg', '.done')
        if os.path.exists(done):
            continue
        while '__' in os.path.basename(p) and not os.path.exists(os.path.join(p, '.ready')):
            time.sleep(10)                                  # stressed package still being written
        t = time.time()
        r = subprocess.run([sys.executable, SEG_SCRIPT, '--frames', os.path.join(p, 'frames'), '--out', os.path.join(p, 'seg')],
                           capture_output=True, text=True)
        if r.returncode:
            print('SEG FAIL', p, r.stderr[-800:], flush=True); continue
        open(done, 'w').write('ok')
        print(f'seg {os.path.basename(p)} {time.time() - t:.0f}s', flush=True)


def evaluate(pkgs):
    sols = dict(kv.split('=') for kv in os.environ.get('SUITE_SOLUTIONS', 'v13=solution_v13,v15=solution').split(','))
    todo = list(pkgs)
    os.makedirs(os.path.join(PKG, 'runs', 'suite'), exist_ok=True)
    while todo:
        ready = [p for p in todo if os.path.exists(os.path.join(p, 'seg', '.done'))]
        if not ready:
            time.sleep(15); continue
        p = ready[0]; todo.remove(p); name = os.path.basename(os.path.normpath(p))
        for sn, sd in sols.items():
            out = os.path.join(PKG, 'runs', 'suite', f'{sn}__{name}.csv')
            env = dict(os.environ, PERCEPTION_DEV='1', PERCEPTION_SEG='cache:' + os.path.join(p, 'seg'))
            r = subprocess.run([sys.executable, os.path.join(PKG, 'inject.py'), '--solution', os.path.join(PKG, sd, 'perception.py'),
                                '--package', p, '--out', out], env=env, capture_output=True, text=True)
            if r.returncode:
                print('RUN FAIL', sn, name, r.stderr[-800:], flush=True); continue
            r = subprocess.run([sys.executable, os.path.join(PKG, 'eval', 'own_eval.py'), out, '--tag', f'suite/{sn}__{name}',
                                '--labels', os.path.join(p, 'labels.json'), '--frames-csv', os.path.join(p, 'frames.csv'),
                                '--solution-dir', os.path.join(PKG, sd)],
                               capture_output=True, text=True)
            print(('EVAL FAIL ' + r.stderr[-600:]) if r.returncode else f'eval {sn} {name} ok', flush=True)


if __name__ == '__main__':
    mode, pkgs = sys.argv[1], [os.path.abspath(p) for p in sys.argv[2:]]
    seg(pkgs) if mode == 'seg' else evaluate(pkgs)
