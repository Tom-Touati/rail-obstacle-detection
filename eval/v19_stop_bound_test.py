"""Synthetic check of item 3a and its stop bound (eval/out/v19_static_fixes.md sections 5.2, 5.5). Tracking module
only; synthetic INS every 50 ms and radar every 0.8 s; the object is measured for the first 10 s, then lost.
    python eval/v19_stop_bound_test.py > eval/out/v19_stop_bound_test.txt"""
import json, os, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, os.path.join(ROOT, 'solution_v19'))
import params as P
P.ODO_GNSS_CHECK = False                         # fixed synthetic GNSS position: the drift check would only warn
from tracking import Ego, RadarTracks

def run(s_obj, speed, end_s=200, extra_meas_s=()):
    """speed(t_s) -> m/s. Returns the list of (t_s, kept, range) once per second."""
    e = Ego(); R = RadarTracks(e)
    odo, log = 0.0, []
    for t in range(0, end_s * 1000 + 1, 50):
        v = speed(t / 1000.0)
        if e.t:
            odo += 0.5 * (v + e.spd[-1]) * 0.05
        e.add(dict(time_ms=t, speed_mps=v, alt_m=0.0, pitch_deg=0.0, lat_deg=32.0, lon_deg=34.9))
        if (t % 800 == 0 and t <= 10_000) or t / 1000.0 in extra_meas_s:
            R.update(dict(time_ms=t, detections=[dict(track_id=7, range_m=s_obj - odo, rcs_dbsm=10.0, detected_count=1,
                                                      track_age_s=t / 1000, last_update_time_ms=t)]))
        if t % 1000 == 0:
            ob = R.objects(t)
            log.append((t / 1000, bool(ob), ob[0]['range'] if ob else None))
    return log

def spans(log):
    out, cur = [], None
    for t, k, _ in log:
        if k and cur is None: cur = t
        if not k and cur is not None: out.append((cur, prev)); cur = None
        prev = t
    if cur is not None: out.append((cur, prev))
    return out

CASES = {
    'a planned: 1 m/s, still 300 m short at 200 s': (510.0, lambda t: 1.0),
    'b planned: stop 5 s after the loss (15 s)': (510.0, lambda t: 1.0 if t < 15 else 0.0),
    'c restart: stop at 15 s, move again at 1 m/s from 100 s': (510.0, lambda t: 1.0 if (t < 15 or t >= 100) else 0.0),
    'd pass-through: 1 m/s, object at 150 m': (150.0, lambda t: 1.0),
    'e revive: stop at 15 s (dropped at 75 s), new radar measurements at 120.0/120.8/121.6 s': (510.0, lambda t: 1.0 if t < 15 else 0.0, (120.0, 120.8, 121.6)),
}
for keep in (True, False):
    P.STALE_KEEP_UNTIL_PASSED = keep
    print(f'STALE_KEEP_UNTIL_PASSED = {keep} (STALE_DROP_S {P.STALE_DROP_S}, STALE_STOP_DROP_S {P.STALE_STOP_DROP_S}, DROP_BEHIND_M {P.DROP_BEHIND_M})')
    for name, (s, sp, *ex) in CASES.items():
        log = run(s, sp, extra_meas_s=ex[0] if ex else ())
        kept = [x for x in log if x[1]]
        last = kept[-1] if kept else None
        print(f'  {name}: kept spans {spans(log)} s; last kept range {round(last[2], 1) if last else None} m')
