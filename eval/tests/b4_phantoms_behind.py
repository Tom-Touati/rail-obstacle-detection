"""B4 (#102): still phantom radar tracks 15-150 m behind each real object. Pre-registered in
eval/out/tests/B4_prereg.md. Real ride, frames and INS unchanged, cached segmentation (v16).

One phantom per run (track id 90), at the still along-track position s = s_obj + gap behind a real object
(near person s 1141.96, far person 1166.45, tripod 1221.92: their radar positions in eval/labels/objects.json),
gap in GAPS. Noise pattern: copied from a real track P in {T0, T1, T2, T3} at P's own report times: every report
of P gives a phantom report (measured when P's is measured; stale repeat otherwise), with P's RCS, detected_count,
track_age_s and P's range residual about its own still fit; range = s - true odometer(t) + residual. Reports with
range > 1200 m are left out (the radar's first tracks start at <= 1176 m). 3 x 5 x 4 = 60 placements.
Mark: seconds under alarm of the phantom (frames with an r90 row at confidence >= 0.3, x 0.2 s) <= 2.0 s for every
placement. Reported: alarm seconds vs gap, max confidence, and the real objects' first alarms.
    python eval/tests/b4_phantoms_behind.py
"""
import json, os, sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ride_harness as H

KEY = 'B4'
OUT = os.path.join(H.TESTS_RUNS, KEY)
OBJS = {'near': 1141.96, 'far': 1166.45, 'tripod': 1221.92}
GAPS = [15, 30, 60, 100, 150]
PATTERNS = [0, 1, 2, 3]


def make(s, src):
    R = H.load_radar()
    P = [(rep, d) for rep in R for d in rep['detections'] if d['track_id'] == src]
    meas = [d for rep, d in P if d['last_update_time_ms'] == rep['time_ms']]
    sp = np.median([d['range_m'] + H.odo_true(d['last_update_time_ms']) for d in meas])
    last = None
    for rep, d in P:
        t = rep['time_ms']
        if d['last_update_time_ms'] == t or last is None:
            tu = d['last_update_time_ms']
            rng = s - H.odo_true(t) + (d['range_m'] + H.odo_true(tu) - sp)
            if rng > 1200 or rng <= 0:
                last = None
                continue
            last = dict(track_id=90, range_m=round(rng, 2), rcs_dbsm=d['rcs_dbsm'], detected_count=d['detected_count'],
                        track_age_s=d['track_age_s'], last_update_time_ms=t)
        rep['detections'].append(dict(last))
    return R


def one(job):
    obj, gap, pat = job
    name = f'{obj}_g{gap}_T{pat}'
    pk = H.make_package(os.path.join(OUT, 'pk_' + name), radar=make(OBJS[obj] + gap, pat))
    csvp = H.run(pk, os.path.join(OUT, 'v16_' + name))
    rows = H.rows_by_id(csvp)
    a = [r['r90']['confidence'] for r in rows.values() if 'r90' in r]
    alarm = sum(c >= 0.3 for c in a)
    S = H.own_eval(csvp, KEY, name)
    return name, dict(obj=obj, gap=gap, pattern=pat, rows=len(a), alarm_frames=alarm, alarm_s=round(alarm * 0.2, 1),
                      pmax=max(a) if a else None, near=H.first_alarm(S, 'person_near'), far=H.first_alarm(S, 'person_far'),
                      tripod=H.first_alarm(S, 'tripod'))


def main():
    os.makedirs(OUT, exist_ok=True)
    H.odo_true(0)                      # load the truth odometer once, before the threads
    jobs = [(o, g, p) for o in OBJS for g in GAPS for p in PATTERNS]
    with ThreadPoolExecutor(4) as ex:
        res = dict(ex.map(one, jobs))
    L = ['# B4 numbers (v16)', '', '| object | gap m | pattern | phantom rows | alarm s (>= 0.3) | max conf | near / far / tripod first alarm m | <= 2 s |',
         '|---|---|---|---|---|---|---|---|']
    for k, r in res.items():
        L.append(f"| {r['obj']} | {r['gap']} | T{r['pattern']} | {r['rows']} | {r['alarm_s']} | {r['pmax']} | {r['near']} / {r['far']} / {r['tripod']} | {r['alarm_s'] <= 2.0} |")
    L += ['', '| gap m | placements | with > 2 s alarm | mean alarm s | max alarm s |', '|---|---|---|---|---|']
    for g in GAPS:
        v = [r['alarm_s'] for r in res.values() if r['gap'] == g]
        L.append(f'| {g} | {len(v)} | {sum(x > 2.0 for x in v)} | {np.mean(v):.1f} | {max(v):.1f} |')
    bad = sum(r['alarm_s'] > 2.0 for r in res.values())
    L += ['', f'placements over 2 s: {bad} of {len(res)} -> **{"PASS" if bad == 0 else "FAIL"}**']
    json.dump(res, open(os.path.join(OUT, 'b4_numbers.json'), 'w', encoding='utf-8'), indent=1)
    open(os.path.join(OUT, 'b4_report.md'), 'w', encoding='utf-8').write('\n'.join(L) + '\n')
    print('\n'.join(L))


if __name__ == '__main__':
    main()
