"""N10: every package with a crop cache through one solution, 3 processes.   python eval/n10/run_all.py <solution_dir> <out dir> [name filter regex]"""
import glob, os, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
H = os.path.expanduser('~'); sol, out = sys.argv[1:3]; rx = sys.argv[3] if len(sys.argv) > 3 else '.'; os.makedirs(out, exist_ok=True); me = os.path.dirname(os.path.abspath(__file__))


VIRT = dict(scenA=['540'], scenF=['717'], scenC=['500,860', '610,920'], scenH=['500,740', '620,900'], scenD=['460,660', '800,880'], scenI=['500,620', '740,900'])   # invented echoes: A, F 50-60 m in front of a person (only for the credit rule, plan amendment A4), else empty track
JOBS = [(c, v) for c in sorted(glob.glob(H + '/n10/cache/*.npz')) if re.search(rx, os.path.basename(c)) for v in [''] + VIRT.get(os.path.basename(c)[:5], [])]


def one(job):
    c, virt = job; n0 = os.path.basename(c)[:-4]; n = n0 + ('@' + virt.replace(',', '+') if virt else ''); pk = f'{H}/v23/pk/' + ('ride' if n0 == 'ride' else f'stress/{n0}' if '__' in n0 else f'synth/{n0}')
    if os.path.exists(f'{out}/{n}.pkl') and os.path.getmtime(f'{out}/{n}.pkl') > max(os.path.getmtime(f) for f in glob.glob(sol + '/*.*')): return None
    r = subprocess.run([sys.executable, me + '/run_pkg.py', sol, pk, c, f'{out}/{n}', f'{H}/n10/csv/v25__{n0}.csv'], capture_output=True, text=True, env=dict(os.environ, OMP_NUM_THREADS='1', OPENBLAS_NUM_THREADS='1', N10_VIRTUAL=virt, N10_PHANTOM=H + '/v23/pk/synth/scenA/radar.json'))
    return r.stdout.strip() or 'FAILED ' + n + r.stderr[-600:]


with ThreadPoolExecutor(int(os.environ.get('NP', 3))) as ex:
    for m in ex.map(one, JOBS):
        if m: print(m, flush=True)
