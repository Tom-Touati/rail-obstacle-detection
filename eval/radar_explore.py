"""Offline exploration of the radar tracks: clock offset vs INS odometer, still-object fit, staleness.
Uses only radar.json and ins.csv."""
import sys, os, json
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'tools', 'dashboard'))
from build_data import load_ins, load_radar
ins, *_ = load_ins(); t = np.array(ins['t']); odo = np.array(ins['odo']); spd=np.array(ins['spd'])
rad = load_radar()
meas = {}
for r in rad:
    for tid, rng, rcs, n, age, tu in r['d']:
        meas.setdefault(tid, {})[tu] = (rng, rcs, n, age, r['t'])
def resid(dt_ms):
    out=[]
    for tid, m in meas.items():
        tu = np.array(sorted(m)); R = np.array([m[k][0] for k in tu])
        s = R + np.interp(tu + dt_ms, t, odo)
        out.append(s - np.median(s))
    return np.concatenate(out)
for dt in range(-3000, 3001, 250):
    r = resid(dt); print(f'{dt:6d} ms  rms {np.sqrt(np.mean(r**2)):.3f}  mad {np.median(np.abs(r)):.3f}')
best = min(range(-4000,4001,10), key=lambda d: np.median(np.abs(resid(d))))
print('best offset (radar clock + d = INS clock), MAD criterion:', best)
best2 = min(range(-4000,4001,10), key=lambda d: np.mean(resid(d)**2))
print('best offset, RMS criterion:', best2)
for tid, m in meas.items():
    tu = np.array(sorted(m)); R = np.array([m[k][0] for k in tu]); rcs=np.array([m[k][1] for k in tu])
    s = R + np.interp(tu + best, t, odo)
    reps = [r for r in rad if any(d[0]==tid for d in r['d'])]
    print(f'T{tid}: measured {len(tu)} / reported {len(reps)}; R {R[0]:.0f}->{R[-1]:.1f}; s_obj median {np.median(s):.2f} sd {np.std(s):.2f}; '
          f'rcs med {np.median(rcs):.1f} sd {np.std(rcs):.1f}; t {(tu[0]-t[0])/1e3:.1f}-{(tu[-1]-t[0])/1e3:.1f}s')
print('ride duration s', (t[-1]-t[0])/1e3, 'odo end', odo[-1])
