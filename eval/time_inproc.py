"""In-process timing: the same solution with the own-track overlap off / on, alternating passes over the ride (dev cache, image-free
frames as in eval/run_debug.py). Median on_frame ms per pass.   python eval/time_inproc.py solution_v23 [passes]"""
import os, sys, time, statistics
PKG = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
MAIN = os.environ.get('RAIL_MAIN', os.path.dirname(PKG) + '/home_assignment_25x1')
sol = sys.argv[1]; n = int(sys.argv[2]) if len(sys.argv) > 2 else 2
os.environ.setdefault('PERCEPTION_DEV', '1'); os.environ.setdefault('PERCEPTION_SEG', 'cache:' + MAIN + '/tools/rails/seg_m2f')
sys.path.insert(0, PKG); sys.path.insert(0, os.path.join(PKG, sol))
import inject, params as P
from perception import Perception
events = list(inject.load_events(MAIN))
res = {False: [], True: []}
for k in range(n):
    for en in (False, True):
        P.OT_ENABLE = en
        p = Perception(); ts = []
        for t, _, _, kind, msg in events:
            if kind == 'ins': p.on_ins(msg)
            elif kind == 'radar': p.on_radar(msg)
            else:
                t0 = time.perf_counter(); p.on_frame(dict(index=msg['index'], time_ms=msg['time_ms'], image=None)); ts.append((time.perf_counter() - t0) * 1000)
        res[en].append(statistics.median(ts))
for en in (False, True):
    print('overlap', 'on ' if en else 'off', [round(x, 1) for x in res[en]], 'median', round(statistics.median(res[en]), 1))
print('difference', round(statistics.median(res[True]) - statistics.median(res[False]), 1), 'ms')
