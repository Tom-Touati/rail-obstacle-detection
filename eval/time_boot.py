"""M1 timing of eval/out/turnout_iter_amendment.md section 4: rounds of interleaved full-ride runs (dev cache) of v16 / v23 / candidate in rotating order,
median on_frame ms of each run, paired differences against v16, bootstrap 95 % CI of the median paired difference (10,000 resamples, seed 1).
    python eval/time_boot.py [rounds=12] [cand=solution_v23c]"""
import json, os, subprocess, sys, statistics
import numpy as np
PKG = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
MAIN = os.environ.get('RAIL_MAIN', os.path.expanduser('~/v23/main'))
n = int(sys.argv[1]) if len(sys.argv) > 1 else 12; cand = sys.argv[2] if len(sys.argv) > 2 else 'solution_v23c'
sols = ['solution_v16', 'solution_v23', cand]
env = dict(os.environ, PERCEPTION_DEV='1', PERCEPTION_SEG='cache:' + MAIN + '/tools/rails/seg_m2f')
os.makedirs(PKG + '/runs/v23', exist_ok=True)
res = {s: [] for s in sols}
for k in range(n):
    order = sols[k % 3:] + sols[:k % 3]
    for s in order:
        out = f'{PKG}/runs/v23/tb_{s}_{k}.csv'
        subprocess.run([sys.executable, PKG + '/inject.py', '--solution', f'{PKG}/{s}/perception.py', '--package', MAIN, '--out', out], env=env, capture_output=True, check=True)
        res[s].append(json.load(open(out + '.run.json'))['on_frame_ms']['median'])
    print('round', k, {s: round(res[s][-1], 1) for s in sols}, flush=True)
rng = np.random.default_rng(1)
rep = {}
for s in sols[1:]:
    d = np.array(res[s]) - np.array(res['solution_v16'])
    bs = [np.median(rng.choice(d, len(d))) for _ in range(10000)]
    rep[s] = dict(median_diff=float(np.median(d)), ci95=[float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))])
    print(s, 'median paired diff vs v16 %.1f ms, bootstrap 95%% CI [%.1f, %.1f]' % (rep[s]['median_diff'], *rep[s]['ci95']))
print('median ms', {s: round(statistics.median(res[s]), 1) for s in sols})
json.dump(dict(rounds=n, runs=res, report=rep), open(PKG + '/eval/out/turnout_final/timing.json', 'w'), indent=1)
