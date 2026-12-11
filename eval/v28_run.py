"""Many replays (eval/v28_replay.py) + own_eval.py, in parallel.
    python eval/v28_run.py <out dir> --pk <file with package paths> --maps <dir> --rot <dir> [--jobs 7] [--ref <dir with v25__<pkg>.csv>] tag=parts tag=parts ...
tag=@<folder> runs another solution folder (v25: solution_v25). --ref: compare the rows of tag v25 with v25's real run, value by value."""
import argparse, csv, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..')); ME = os.path.dirname(os.path.abspath(__file__))
ap = argparse.ArgumentParser(); ap.add_argument('out'); ap.add_argument('--pk', required=True); ap.add_argument('--maps', required=True); ap.add_argument('--rot', required=True); ap.add_argument('--jobs', type=int, default=7); ap.add_argument('--ref'); ap.add_argument('tags', nargs='+'); a = ap.parse_args()
K = lambda f: [(r['time_ms'], r['object_id'], r['class'], round(float(r['range_m']), 2), round(float(r['confidence']), 3)) for r in csv.DictReader(open(f, encoding='utf-8'))]


def one(job):
    (tag, parts), p = job; n = os.path.basename(os.path.normpath(p)); o = os.path.join(a.out, f'{tag}__{n}'); summ = os.path.join(ROOT, 'eval', 'out', 'v28', f'{tag}__{n}', 'summary.json')
    if os.path.exists(summ):
        return f'{tag} {n} exists'
    sol = os.path.join(ROOT, parts[1:] if parts[:1] == '@' else 'solution_v28'); e = dict(os.environ, V28_PARTS='n9,n18,id' if parts == '@solution_v28_blob' else '' if parts[:1] == '@' else parts, V26_BLOB='1' if parts == '@solution_v28_blob' else '0', OMP_NUM_THREADS='1', OPENBLAS_NUM_THREADS='1', PYTHONDONTWRITEBYTECODE='1')
    r = subprocess.run([sys.executable, ME + '/v28_replay.py', sol, p, o, '--maps', os.path.join(a.maps, n + '.npz'), '--rot', a.rot], env=e, capture_output=True, text=True)
    if r.returncode:
        return f'RUN FAIL {tag} {n} {r.stderr[-900:]}'
    s = subprocess.run([sys.executable, ME + '/own_eval.py', o + '.csv', '--tag', f'v28/{tag}__{n}', '--labels', os.path.join(p, 'labels.json'), '--frames-csv', os.path.join(p, 'frames.csv'), '--solution-dir', sol], env=e, capture_output=True, text=True)
    if s.returncode:
        return f'EVAL FAIL {tag} {n} {s.stderr[-500:]}'
    m = ''
    if a.ref and tag.startswith('v25'):
        x, y = K(o + '.csv'), K(os.path.join(a.ref, f'v25__{n}.csv')); m = f' rows differing from the real run: {len(set(x) ^ set(y))} of {len(y)}'
    return f'{tag} {r.stdout.strip()}{m}'


jobs = [(t.split('=', 1), p) for p in open(a.pk).read().split() for t in a.tags]; os.makedirs(a.out, exist_ok=True)
with ThreadPoolExecutor(a.jobs) as ex:
    for m in ex.map(one, jobs):
        print(m, flush=True)
