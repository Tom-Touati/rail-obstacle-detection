"""Synthetic check of the item-3a stop bound (eval/out/v19_static_fixes.md section 5.2). Tracking module only."""
import os, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, os.path.join(ROOT, 'solution_v19'))
from tracking import Ego, RadarTracks
import params as P

def run(case):
    e = Ego(); R = RadarTracks(e)
    s_obj, odo, t, tid = 800.0, 0.0, 0, 7
    log = []
    for step in range(0, 400_000, 50):          # 400 s, INS every 50 ms
        t = step
        if case == 'slow':
            v = 1.0
        else:                                    # stop 5 s after the radar loses the object (lost at 10 s)
            v = 1.0 if t < 15_000 else 0.0
        if e.t:
            odo += v * 0.05
        e.add(dict(time_ms=t, speed_mps=v, alt_m=0.0, pitch_deg=0.0, lat_deg=32.0, lon_deg=34.9))
        if t % 800 == 0 and t <= 10_000:          # measured for 10 s
            R.update(dict(time_ms=t, detections=[dict(track_id=tid, range_m=s_obj - odo, rcs_dbsm=10.0, detected_count=1,
                                                      track_age_s=t / 1000, last_update_time_ms=t)]))
        if t % 1000 == 0:
            obs = R.objects(t)
            log.append((t / 1000, bool(obs), obs[0]['range'] if obs else None))
    return log

for case in ('slow', 'stop'):
    log = run(case)
    kept = [x for x in log if x[1]]
    print(case, 'kept from', kept[0][0], 's to', kept[-1][0], 's; last range', round(kept[-1][2], 1), 'm; frames', len(kept), 'of', len(log))
