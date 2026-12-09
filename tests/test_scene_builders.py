"""Known answers for the radar scene builders: a still fake object keeps range + odometer constant."""
import os
import numpy as np
from _util import load, check

STILL_SD_MAX_M = 1.5        # solution/params.py STILL_SD_MAX_M


def _tracks(R, ids):
    out = {}
    for rep in R:
        for d in rep['detections']:
            if d['track_id'] in ids and d['last_update_time_ms'] == rep['time_ms']:
                out.setdefault(d['track_id'], []).append((rep['time_ms'], d['range_m']))
    return out


def test_clutter_tracks_are_still():
    RF = load('radar_faults')
    import json
    R0 = json.load(open(os.path.join(RF.ROOT, 'radar.json')))
    R = RF.alter(R0, 'clutter', np.random.default_rng(47))
    T = _tracks(R, set(range(200, 206)))
    check(len(T) == 6, f'expected 6 clutter tracks, got {len(T)}')
    for tid, v in T.items():
        t = np.array([a for a, _ in v], float); s = np.array([r + RF.odo(a) for a, r in v])
        check(s.std() <= STILL_SD_MAX_M, f'clutter track {tid}: sd of range + odometer {s.std():.2f} m > {STILL_SD_MAX_M}')
        if len(v) >= 3:
            slope = np.polyfit((t - t[0]) / 1000.0, s, 1)[0]
            check(abs(slope) < 0.3, f'clutter track {tid}: range + odometer drifts {slope:.2f} m/s (a still object: 0)')


def test_moving_copy_starts_at_first_report_and_v0_is_still():
    MC = load('moving_radar_check')
    import json
    R0 = json.load(open(os.path.join(MC.ROOT, 'radar.json')))
    R = MC.make_radar(0.0)
    reps = [rep['time_ms'] for rep in R if any(d['track_id'] == 90 for d in rep['detections'])]
    check(reps and reps[0] == R0[0]['time_ms'], f'copied track starts {((reps[0] if reps else 0) - R0[0]["time_ms"]) / 1000:.1f} s '
          'after the first radar report (requested: from the first report)')
    T = _tracks(R, {90})[90]
    s = np.array([r + MC.odo(a) for a, r in T])
    check(abs(np.median(s) - MC.S0) < 1.0, f'v = 0 copy sits at {np.median(s):.1f} m, requested {MC.S0}')
    check(s.std() <= STILL_SD_MAX_M, f'v = 0 copy: sd of range + odometer {s.std():.2f} m')
