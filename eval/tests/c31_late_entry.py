"""C31 (#165): an object entering the track late, radar-only part (PRODUCTION_CONDITIONS test 2 without the image
paste). Pre-registered in eval/out/tests/C31_prereg.md.

A new radar track (id 95) is added to the real ride: an object that is on the track from entry time te on, at the
along-track position s = odo(te) + D (D = 150, 60, 30 m). te = the first radar report at or after 60.0 s after the
first radar report (the train runs at about 8.4 m/s there). Report pattern (measured / stale, RCS, detected_count,
track_age_s, range residual about the still fit) is copied report by report from the real near-person track T3,
starting at T3's first report. Images unchanged: the camera sees nothing there (lower bound for D = 150 / 60 m;
D = 30 m is at the edge of the camera's ~28 m blind zone).
Mark (test 2): an alarm row (object r95, confidence >= 0.3) within 2.4 s of te AND while its true range >= 20 m.
    python eval/tests/c31_late_entry.py
"""
import json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ride_harness as H

KEY = 'C31'
OUT = os.path.join(H.TESTS_RUNS, KEY)
DS = [150.0, 60.0, 30.0]


def make(D):
    R = H.load_radar()
    t0 = R[0]['time_ms']
    T3 = [(rep['time_ms'], d) for rep in R for d in rep['detections'] if d['track_id'] == 3]
    s3 = np.median([d['range_m'] + H.odo_true(d['last_update_time_ms']) for _, d in T3])
    res = {d['last_update_time_ms']: d['range_m'] + H.odo_true(d['last_update_time_ms']) - s3 for _, d in T3}
    i0 = next(i for i, rep in enumerate(R) if rep['time_ms'] >= t0 + 60000)
    te = R[i0]['time_ms']
    s = H.odo_true(te) + D
    last = None
    for k, rep in enumerate(R[i0:]):
        if k >= len(T3):
            break
        t_o, d = T3[k]
        t = rep['time_ms']
        if d['last_update_time_ms'] == t_o or last is None:
            rng = s - H.odo_true(t) + res[d['last_update_time_ms']]
            if rng <= 0:
                break
            last = dict(track_id=95, range_m=round(rng, 2), rcs_dbsm=d['rcs_dbsm'], detected_count=d['detected_count'],
                        track_age_s=d['track_age_s'], last_update_time_ms=t)
        rep['detections'].append(dict(last))
    return R, te, s


def main():
    os.makedirs(OUT, exist_ok=True)
    L = ['# C31 numbers (v16, radar-only late entry, cached segmentation)', '',
         '| D m | entry te (s after first radar report) | first row: s after te / true range m / conf | first alarm (>= 0.3): s after te / range m | max conf of r95 | pass |',
         '|---|---|---|---|---|---|']
    out = {}
    for D in DS:
        R, te, s = make(D)
        pk = H.make_package(os.path.join(OUT, f'pk_D{D:.0f}'), radar=R)
        rows = H.rows_by_id(H.run(pk, os.path.join(OUT, f'v16_D{D:.0f}')))
        first = alarm = None; pmax = 0.0
        for t in sorted(rows):
            r = rows[t].get('r95')
            if r is None or t < te:
                continue
            z = s - H.odo_true(t)
            pmax = max(pmax, r['confidence'])
            first = first or ((t - te) / 1000, round(z, 1), r['confidence'])
            if alarm is None and r['confidence'] >= 0.3:
                alarm = ((t - te) / 1000, round(z, 1))
        ok = alarm is not None and alarm[0] <= 2.4 and alarm[1] >= 20.0
        out[D] = dict(te=te, s=s, first=first, alarm=alarm, pmax=pmax, ok=ok)
        L.append(f"| {D:.0f} | {(te - R[0]['time_ms']) / 1000:.1f} | {first} | {alarm} | {pmax:.3f} | {'PASS' if ok else 'FAIL'} |")
    json.dump(out, open(os.path.join(OUT, 'c31_numbers.json'), 'w', encoding='utf-8'), indent=1)
    open(os.path.join(OUT, 'c31_report.md'), 'w', encoding='utf-8').write('\n'.join(L) + '\n')
    print('\n'.join(L))


if __name__ == '__main__':
    main()
