"""C30 (#164): INS speed error, INS gap and GNSS jump on the real ride (INS / map parts of PRODUCTION_CONDITIONS
test 10). Pre-registered in eval/out/tests/C30_prereg.md. Frames and radar unchanged; the ins.csv given to the
solution is altered (own_eval and the truth always use the true INS):
  clean    unchanged
  spd102   speed_mps x 1.02 on every row
  gap3s    INS rows with time in [t0 + 140.0 s, t0 + 143.0 s) deleted (t0 = first INS time; train braking)
  gnssN30  lat_deg + 30 m (north; the line runs about 6 deg off north-south) on every row
  gnssS30  lat_deg - 30 m
Marks (v16):
  stale (spd102, gap3s): far person (radar track 1, shadowed, last measured at 105 s) from 30 s after its last
          measurement: row kept in >= 95 % of frames with true range >= 2 m AND p90 |range error| < 3 m
  gnss (gnssN30, gnssS30): near and far person first alarm (conf >= 0.3) within 15 % of clean, AND FA s (conf >= 0.3)
          <= 2 s
v18 and v19 are run and reported, no mark.
    python eval/tests/c30_ins_gnss.py
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ride_harness as H

KEY = 'C30'
OUT = os.path.join(H.TESTS_RUNS, KEY)
CASES = ['clean', 'spd102', 'gap3s', 'gnssN30', 'gnssS30']
S_FAR = 1167.2


def alter(rows, case):
    t0 = int(rows[0]['time_ms'])
    out = []
    for r in rows:
        r = dict(r)
        t = int(r['time_ms'])
        if case == 'spd102':
            r['speed_mps'] = repr(float(r['speed_mps']) * 1.02)
        elif case == 'gap3s' and t0 + 140000 <= t < t0 + 143000:
            continue
        elif case in ('gnssN30', 'gnssS30'):
            r['lat_deg'] = repr(float(r['lat_deg']) + (30.0 if case == 'gnssN30' else -30.0) / 110574.0)
        out.append(r)
    return out


def main():
    os.makedirs(OUT, exist_ok=True)
    R = H.load_radar()
    t_far = H.last_meas_ms(R, 1) + 30000
    ins = H.load_ins_rows()
    res = {}
    L = ['# C30 numbers', '', f'far person stale window: frames from {t_far} (last measurement + 30 s)', '',
         '| version | case | far stale: kept / frames, median err, p90 abs, max abs | near first alarm | far first alarm | FA s >= 0.3 | FA s all | mark |',
         '|---|---|---|---|---|---|---|---|']
    for sol in ('v16', 'v18', 'v19'):
        S = {}
        for c in CASES:
            pk = H.make_package(os.path.join(OUT, 'pk_' + c), ins_rows=alter(ins, c))
            csvp = H.run(pk, os.path.join(OUT, f'{sol}_{c}'), sol=sol)
            S[c] = H.own_eval(csvp, KEY, f'{sol}_{c}')
            st = H.stale_metric(csvp, 'r1', S_FAR, t_far)
            na, fa_ = H.first_alarm(S[c], 'person_near'), H.first_alarm(S[c], 'person_far')
            fa = S[c]['false_alarms']['conf>=0.3']['seconds_under_false_alarm']
            faall = S[c]['false_alarms']['conf>=0']['seconds_under_false_alarm']
            if c in ('spd102', 'gap3s'):
                ok = st['passed']
            elif c.startswith('gnss'):
                n0, f0 = H.first_alarm(S['clean'], 'person_near'), H.first_alarm(S['clean'], 'person_far')
                ok = (na is not None and abs(na - n0) <= 0.15 * n0 and fa_ is not None and abs(fa_ - f0) <= 0.15 * f0 and fa <= 2.0)
            else:
                ok = None
            res[f'{sol}_{c}'] = dict(stale=st, near=na, far=fa_, fa=fa, fa_all=faall, ok=ok)
            mark = '-' if ok is None else (('PASS' if ok else 'FAIL') if sol == 'v16' else ('(pass)' if ok else '(fail)'))
            f = lambda x: '-' if x is None else f'{x:.2f}'
            L.append(f"| {sol} | {c} | {st['kept']}/{st['frames']}, {f(st['median_err'])}, {f(st['p90_abs'])}, {f(st['max_abs'])} | {na} | {fa_} | {fa} | {faall} | {mark} |")
            print(L[-1], flush=True)
    json.dump(res, open(os.path.join(OUT, 'c30_numbers.json'), 'w', encoding='utf-8'), indent=1)
    open(os.path.join(OUT, 'c30_report.md'), 'w', encoding='utf-8').write('\n'.join(L) + '\n')


if __name__ == '__main__':
    main()
