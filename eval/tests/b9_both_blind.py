"""B9 (#113): radar outage while the camera is degraded (night). Pre-registered in eval/out/tests/B9_prereg.md.

Images: clean ride segmentation, or the existing night stress package's segmentation (runs/pk/ride__night/seg; same
frames.csv / ins.csv / radar.json as the ride). Radar: unchanged, or a whole-sensor outage: every report with
time in [t0 + 106.0 s, t0 + 146.0 s) has no detections (t0 = first radar report; the far person's track 1 is last
measured at ~105.4 s, so the outage covers its shadowed period and also makes the near person and tripod stale).
Cases: {clean, night} x {radar ok, outage}, versions v16 (mark) and v19 (reported).
Mark (v16, night + outage): far person (track 1), frames from 30 s after its last measurement with true range >= 2 m:
row kept in >= 95 % AND p90 |range error| < 3 m. Near person (r3) and tripod (r0) from 30 s after their last
measurement before the outage end: same numbers reported, no mark.
    python eval/tests/b9_both_blind.py
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ride_harness as H

KEY = 'B9'
OUT = os.path.join(H.TESTS_RUNS, KEY)
NIGHT_SEG = os.path.join(H.MAIN, 'runs', 'pk', 'ride__night', 'seg')
OBJ = {'person_far': ('r1', 1, 1167.2), 'person_near': ('r3', 3, 1142.3), 'tripod': ('r0', 0, 1221.92)}


def outage(R):
    t0 = R[0]['time_ms']
    for rep in R:
        if t0 + 106000 <= rep['time_ms'] < t0 + 146000:
            rep['detections'] = []
    return R


def main():
    os.makedirs(OUT, exist_ok=True)
    res = {}
    L = ['# B9 numbers', '', '| version | images | radar | object | stale from (s after t0) | kept / frames | median err m | p90 abs m | max abs m | mark |',
         '|---|---|---|---|---|---|---|---|---|---|']
    for rad in ('ok', 'outage'):
        R = H.load_radar() if rad == 'ok' else outage(H.load_radar())
        t0 = R[0]['time_ms']
        pk = H.make_package(os.path.join(OUT, 'pk_' + rad), radar=R)
        for sol in ('v16', 'v19'):
            for img, seg in (('clean', H.RIDE_SEG), ('night', NIGHT_SEG)):
                csvp = H.run(pk, os.path.join(OUT, f'{sol}_{img}_{rad}'), seg=seg, sol=sol)
                for name, (oid, tid, s) in OBJ.items():
                    tf = H.last_meas_ms(R, tid) if name == 'person_far' else \
                        max(rep['time_ms'] for rep in R if rep['time_ms'] < t0 + 146000 and any(
                            d['track_id'] == tid and d['last_update_time_ms'] == rep['time_ms'] for d in rep['detections']))
                    st = H.stale_metric(csvp, oid, s, tf + 30000)
                    res[f'{sol}_{img}_{rad}_{name}'] = dict(st, stale_from_ms=tf)
                    mark = ('PASS' if st['passed'] else 'FAIL') if (sol, img, rad, name) == ('v16', 'night', 'outage', 'person_far') else '-'
                    f = lambda x: '-' if x is None else f'{x:.2f}'
                    L.append(f"| {sol} | {img} | {rad} | {name} | {(tf - t0) / 1000:.1f} | {st['kept']}/{st['frames']} | {f(st['median_err'])} | "
                             f"{f(st['p90_abs'])} | {f(st['max_abs'])} | {mark} |")
                    print(L[-1], flush=True)
    json.dump(res, open(os.path.join(OUT, 'b9_numbers.json'), 'w', encoding='utf-8'), indent=1)
    open(os.path.join(OUT, 'b9_report.md'), 'w', encoding='utf-8').write('\n'.join(L) + '\n')


if __name__ == '__main__':
    main()
