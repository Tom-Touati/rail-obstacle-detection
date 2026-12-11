"""N1: run one solution folder over a list of packages, 4 processes.   python eval/n1/run_all.py <solution> <out dir> <set: VAR|AJ|RIDE>..."""
import json, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
H = os.path.expanduser('~'); ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_variants import V, SW
S = dict(VAR={v[0]: (f'{H}/n1/pk/{v[0]}', v[6]) for v in V if v[4] > 0}, VAR9={v[0]: (f'{H}/n1/pk/{v[0]}', v[6]) for v in V if v[4] < 0}, SWITCH={v[0]: (f'{H}/n1/pk/{v[0]}', v[6]) for v in SW}, AJ={s: (f'{H}/v23/pk/synth/scen{s}', 'A-J') for s in 'ABCDEFGHIJ'}, RIDE={'ride': (f'{H}/v23/pk/ride', 'ride')})
ALL = {k: v for d in S.values() for k, v in d.items()}
sol, out = sys.argv[1:3]; PK = {k: v for s in sys.argv[3:] for k, v in (S[s] if s in S else {s: ALL[s]}).items()}; os.makedirs(out, exist_ok=True)
old = json.load(open(out + '/packages.json')) if os.path.exists(out + '/packages.json') else {}; json.dump({**old, **PK}, open(out + '/packages.json', 'w'))


def one(k):
    r = subprocess.run([sys.executable, os.path.join(ROOT, 'eval/n1/dbg.py'), sol, PK[k][0], f'{out}/{k}.json'], capture_output=True, text=True, env=dict(os.environ, OMP_NUM_THREADS='1', OPENBLAS_NUM_THREADS='1', N1_PKG=k))
    return k if r.returncode else None if 'frames' in r.stdout else k, r.stderr[-900:] if r.returncode else ''


with ThreadPoolExecutor(4) as ex:
    for k, e in ex.map(one, PK):
        if k: print('FAILED', k, e)
