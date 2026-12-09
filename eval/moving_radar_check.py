"""Moving-object check (DECISIONS #47; prompted by eval/PRODUCTION_CONDITIONS.md weakness 1). Radar only, no image change:
a synthetic track (id 90) is added to the real ride's radar.json for an object that moves along the line at speed v
(m/s, + = away from the train, - = towards it), starting at odometer position S0 when the ride starts. Its detection
pattern (measured / stale, RCS, range residual) is copied report by report from the real near-person track T3, so only
the motion differs. The solution then runs on the full ride with the dev segmentation cache (the camera sees nothing
there, so a row can come only from the radar path: confirmed objects are floored at 0.16).

Metric: of the frames where the object is 5-700 m ahead, the share with a row within max(5 m, 3 %) of its true range
(any confidence), and the median |range error| of those rows. v = 0 is the control.

    python eval/moving_radar_check.py            -> eval/out/moving_radar.md
"""
import csv, json, os, shutil, subprocess, sys
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
import label_crops as LC

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
S0 = float(os.environ.get('MOVING_S0', 900.0))     # start odometer position; 300 / 500 added after audit W1
SPEEDS = [float(x) for x in os.environ['MOVING_SPEEDS'].split(',')] if os.environ.get('MOVING_SPEEDS') else [0.0, 0.5, 1.4, -1.4, 3.0, -8.0, 8.0]
TSTART = float(os.environ.get('MOVING_TSTART', 0))   # s after ride start when the object appears (audit X1)
AHEAD = float(os.environ.get('MOVING_AHEAD', 400))   # m ahead of the train at TSTART (used when TSTART > 0)
PHASE = int(os.environ.get('MOVING_PHASE', 0))     # offset into T3's report pattern (audit Y1)
TAG = (f'_t{int(TSTART)}' if TSTART else '') + (f'_p{PHASE}' if PHASE else '') + ('' if S0 == 900.0 else f'_s{int(S0)}')


def odo(t):
    return float(np.interp(t, LC.ride.t, LC.ride.odo))


def make_radar(v):
    R = json.load(open(os.path.join(ROOT, 'radar.json')))
    t0 = R[0]['time_ms']
    T3 = {}
    for rep in R:
        for d in rep['detections']:
            if d['track_id'] == 3:
                T3[rep['time_ms']] = d
    # residual of each measured T3 report about its still-object fit
    tu = sorted({d['last_update_time_ms'] for d in T3.values()})
    s3 = np.median([T3_d['range_m'] + odo(T3_d['last_update_time_ms']) for T3_d in T3.values()])
    res = {d['last_update_time_ms']: d['range_m'] + odo(d['last_update_time_ms']) - s3 for d in T3.values()}
    # T3's report pattern is replayed from the first report of the ride (fix after audit V1: T3 itself starts 45.6 s in,
    # which capped the frames that could ever see the copy at 0.29 for v = -8)
    pattern = sorted(T3.items())
    last = None
    ts = t0 + TSTART * 1000.0
    s_start = odo(ts) + AHEAD if TSTART else S0
    k = -1
    for rep in R:
        t = rep['time_ms']
        if t < ts:
            continue
        k += 1
        t_o, d = pattern[(k + PHASE) % len(pattern)]
        measured = d['last_update_time_ms'] == t_o
        if measured or last is None:
            s = s_start + v * (t - ts) / 1000.0
            rng = s - odo(t) + res.get(d['last_update_time_ms'], 0.0)
            if not (0 < rng < 1300):
                last = None
                continue
            last = dict(track_id=90, range_m=round(rng, 2), rcs_dbsm=d['rcs_dbsm'], detected_count=d['detected_count'],
                        track_age_s=d['track_age_s'], last_update_time_ms=t)
        rep['detections'].append(dict(last))
    return R


def main():
    out_md = [f'Moving-object check (radar only; track copied from T3 report by report, moving at v; start S0 = {S0:.0f} m, appears at t = {TSTART:.0f} s, {AHEAD:.0f} m ahead if t > 0)', '',
              '| v m/s | frames 5-700 m ahead | of those with a radar report of it in the last 2.4 s (ceiling) | with a row on it | median abs range error of those rows | max confidence |',
              '|---|---|---|---|---|---|']
    frames = list(csv.DictReader(open(os.path.join(ROOT, 'frames.csv'))))
    R0 = json.load(open(os.path.join(ROOT, 'radar.json')))
    t0 = R0[0]['time_ms']
    tmp = os.path.join(ROOT, 'runs', 'moving')
    os.makedirs(tmp, exist_ok=True)
    for v in SPEEDS:
        pk = os.path.join(tmp, f'pk{TAG}_v{v:+.1f}')
        os.makedirs(pk, exist_ok=True)
        for f in ('frames.csv', 'ins.csv'):
            shutil.copy(os.path.join(ROOT, f), pk)
        if not os.path.exists(os.path.join(pk, 'frames')):
            # frames.csv points at frames/<file>; a junction avoids copying the images
            subprocess.run(['cmd', '/c', 'mklink', '/J', os.path.join(pk, 'frames'), os.path.join(ROOT, 'frames')],
                           capture_output=True)
        RV = make_radar(v)
        rep90 = sorted(r_['time_ms'] for r_ in RV if any(d_['track_id'] == 90 for d_ in r_['detections']))
        json.dump(RV, open(os.path.join(pk, 'radar.json'), 'w'))
        res = os.path.join(tmp, f'results{TAG}_v{v:+.1f}.csv')
        env = dict(os.environ, PERCEPTION_DEV='1', PERCEPTION_SEG='cache:' + os.path.join(ROOT, 'tools', 'rails', 'seg_m2f'))
        r = subprocess.run([sys.executable, os.path.join(ROOT, 'inject.py'), '--solution', os.path.join(ROOT, 'solution', 'perception.py'),
                            '--package', pk, '--out', res], env=env, capture_output=True, text=True)
        if r.returncode:
            print(r.stderr[-1500:]); return
        rows = {}
        for row in csv.DictReader(open(res)):
            rows.setdefault(int(row['time_ms']), []).append(row)
        n = hit = ceil = 0; errs = []; pmax = 0.0
        for fr in frames:
            t = int(fr['time_ms']) - 175                               # exposure time
            ts = t0 + TSTART * 1000.0
            if t < ts:
                continue
            Z = (odo(ts) + AHEAD if TSTART else S0) + v * (t - ts) / 1000.0 - odo(t)
            if not (5 <= Z <= 700):
                continue
            n += 1
            j = np.searchsorted(rep90, int(fr['time_ms']), side='right')
            ceil += bool(j and int(fr['time_ms']) - rep90[j - 1] <= 2400)
            gate = max(5.0, 0.03 * Z)
            c = [(abs(float(x['range_m']) - Z), float(x['confidence'])) for x in rows.get(int(fr['time_ms']), [])
                 if abs(float(x['range_m']) - Z) <= gate]
            if c:
                hit += 1; e, p = min(c); errs.append(e); pmax = max(pmax, max(q for _, q in c))
        out_md.append(f'| {v:+.1f} | {n} | {ceil} ({ceil / max(1, n):.2f}) | {hit} ({hit / max(1, n):.2f}) | {np.median(errs) if errs else float("nan"):.1f} m | {pmax:.2f} |')
        print(out_md[-1], flush=True)
    out_md += ['', 'Rows within the gate may also come from a real ride object at the same range (the near person, the turnouts);',
               'the v = 0 control shows the still-object baseline.']
    open(os.path.join(ROOT, 'eval', 'out', f'moving_radar{TAG}.md'), 'w', encoding='utf-8').write('\n'.join(out_md) + '\n')


if __name__ == '__main__':
    main()
