"""FINAL suite run: all 83 packages x (v16, v23, v23c) through run_suite.py eval (dev cache), 4 workers; then links for turnout_score.py.
    python eval/final_suite.py run | link"""
import glob, os, subprocess, sys
PKG = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
V = os.path.expanduser('~/v23/pk')
pk = [V + '/ride'] + sorted(glob.glob(V + '/synth/scen*')) + sorted(glob.glob(V + '/stress/*'))
if len(sys.argv) > 2 and sys.argv[2] == 'stress':
    pk = [p for p in pk if '/stress/' not in p or os.path.exists(os.path.expanduser('~/v23/.done/stress_' + os.path.basename(p)))]
SOL = {'f16': 'solution_v16', 'f23': 'solution_v23', 'f23c': 'solution_v23c'}
if sys.argv[1] == 'run':
    part = [p for p in pk if ('/stress/' in p) == (sys.argv[2] == 'stress')] if len(sys.argv) > 2 else pk
    part = [p for p in part if not os.path.exists(f'{PKG}/eval/out/suite/f23c__{os.path.basename(p)}/summary.json')]
    ps = [subprocess.Popen([sys.executable, 'eval/run_suite.py', 'eval'] + part[i::4], cwd=PKG, env=dict(os.environ, SUITE_SOLUTIONS=','.join(f'{k}={v}' for k, v in SOL.items())),
                           stdout=open(f'{PKG}/eval/out/turnout_final/suite_{sys.argv[2]}_w{i}.log', 'w'), stderr=subprocess.STDOUT) for i in range(4)]
    [p.wait() for p in ps]
    open(f'{PKG}/eval/out/turnout_final/SUITE_DONE_{sys.argv[2]}', 'w').write(str(len(part)))
else:
    d = f'{PKG}/eval/out/turnout_final/suite'; os.makedirs(d, exist_ok=True)
    for p in pk:
        n = os.path.basename(p)
        for sol, tag in (('v16', 'f16'), ('v23', 'f23'), ('v23c', 'f23c')):
            src = f'{PKG}/eval/out/suite/{tag}__{n}'
            if os.path.isdir(src):
                dst = f'{d}/{sol}__{n}'
                if not os.path.islink(dst):
                    os.symlink(src, dst)
