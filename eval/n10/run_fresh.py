"""N10 second step: the runs of eval/out/n10b_plan.md (scenes B and J, invented echoes 90+ on the persons, one more empty echo), v25 code, 3 processes.  python eval/n10/run_fresh.py <out dir>"""
import os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
H = os.path.expanduser('~'); out = sys.argv[1]; me = os.path.dirname(os.path.abspath(__file__)); os.makedirs(out, exist_ok=True)
JOBS = [('B', '650,780', e) for e in ('', '600', '630', '700', '750', '730', '760', '830', '880')] + [('J', '820', e) for e in ('', '770', '800', '870', '920')]


def one(j):
    s, p, e = j; v = p + (',' + e if e else ''); n = f'fresh{s}@{v.replace(",", "+")}'
    r = subprocess.run([sys.executable, me + '/run_pkg.py', os.path.join(me, '..', '..', 'solution_v25'), f'{H}/v23/pk/synth/scen{s}', f'{H}/n10/fresh/scen{s}.npz', f'{out}/{n}'], capture_output=True, text=True, env=dict(os.environ, OMP_NUM_THREADS='1', N10_VIRTUAL=v, N10_DROP='14', N10_PHANTOM=H + '/v23/pk/synth/scenA/radar.json'))
    return r.stdout.strip() or 'FAILED ' + n + r.stderr[-500:]


with ThreadPoolExecutor(3) as ex: [print(m, flush=True) for m in ex.map(one, JOBS)]
