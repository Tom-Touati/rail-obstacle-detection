"""Interleaved timing of two solutions on the ride (dev cache): median on_frame ms of N alternating runs each.
    python eval/time_pair.py solution_v16 solution_v23 [N]"""
import json, os, subprocess, sys, statistics
a, b = sys.argv[1], sys.argv[2]; n = int(sys.argv[3]) if len(sys.argv) > 3 else 3
MAIN = os.environ.get('RAIL_MAIN', os.path.dirname(PKG) + '/home_assignment_25x1')
env = dict(os.environ, PERCEPTION_DEV='1', PERCEPTION_SEG='cache:' + MAIN + '/tools/rails/seg_m2f')
res = {a: [], b: []}
for k in range(n):
    for s in (a, b):
        out = f'runs/v23/time_{os.path.basename(s)}_{k}.csv'
        subprocess.run([sys.executable, MAIN + '/inject.py', '--solution', s + '/perception.py', '--package', MAIN, '--out', out], env=env, capture_output=True)
        res[s].append(json.load(open(out + '.run.json'))['on_frame_ms']['median'])
for s in (a, b):
    print(s, [round(x, 1) for x in res[s]], 'median', round(statistics.median(res[s]), 1))
print('difference of medians', round(statistics.median(res[b]) - statistics.median(res[a]), 1), 'ms')
