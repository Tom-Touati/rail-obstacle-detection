"""N27: a list of packages through one solution, 2 processes.   python eval/n27/run_all.py <solution_dir> <out dir> <names...>
names: A..J, ride, SA SG SF SI (person on a switch), suffix +map = with a map entry at the person's place"""
import os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
H = os.path.expanduser('~'); sol, out = sys.argv[1:3]; me = os.path.dirname(os.path.abspath(__file__)); os.makedirs(out, exist_ok=True)
BASE, AT = dict(SA='A', SG='G', SF='F', SI='I'), dict(SA=600., SG=560., SF=593.5, SI=800.)


def one(n):
    k = n.replace('+map', ''); s = BASE.get(k, k); pk = f'{H}/suite/pk/ride' if k == 'ride' else f'{H}/n27/pk/{k}' if k in BASE else f'{H}/suite/eval/synth/scen{s}'; c = 'ride' if k == 'ride' else 'scen' + s
    e = dict(os.environ, OMP_NUM_THREADS='1', OPENBLAS_NUM_THREADS='1'); e.update(N27_MAP=str(AT[k])) if '+map' in n else None
    r = subprocess.run([sys.executable, me + '/run_pkg.py', sol, pk, f'{H}/v25/crop_cache/{c}.npz', f'{out}/{n}'] + ([] if k in BASE else [f'{H}/v25/suite/runs/suite/v25__{c}.csv']), capture_output=True, text=True, env=e)
    return r.stdout.strip() or 'FAILED ' + n + r.stderr[-900:]


with ThreadPoolExecutor(2) as ex:
    for m in ex.map(one, sys.argv[3:]): print(m, flush=True)
