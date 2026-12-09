"""C29 (#163): radar track-id reuse / new id / split on the real ride (PRODUCTION_CONDITIONS test 7c).
Pre-registered in eval/out/tests/C29_prereg.md. Frames and INS unchanged; radar.json altered from the halfway report
time tm = (first + last radar report time) / 2:
  newid  the near person's detections (id 3) carry id 103 from tm on
  reuse  from tm on, the near person's detections carry id 2 (turnout_2's id) and turnout_2's detections carry id 102
  split  from tm on, every near-person detection is also sent a second time as id 103 (same values)
Marks per case (v16): near person first alarm (conf >= 0.3, any class) within 10 % of the clean run; coverage
unchanged (every band's conf >= 0 any-class coverage share >= clean - 0.01); no duplicate rows (duplicate_frames = 0
for the near person at conf >= 0). v19 is run and reported, no mark.
    python eval/tests/c29_radar_ids.py
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ride_harness as H

KEY = 'C29'
OUT = os.path.join(H.TESTS_RUNS, KEY)
CASES = ['clean', 'newid', 'reuse', 'split']


def alter(R, case):
    tm = (R[0]['time_ms'] + R[-1]['time_ms']) // 2
    for rep in R:
        if rep['time_ms'] < tm or case == 'clean':
            continue
        add = []
        for d in rep['detections']:
            if case == 'newid' and d['track_id'] == 3:
                d['track_id'] = 103
            elif case == 'reuse' and d['track_id'] in (2, 3):
                d['track_id'] = {2: 102, 3: 2}[d['track_id']]
            elif case == 'split' and d['track_id'] == 3:
                e = dict(d); e['track_id'] = 103; add.append(e)
        rep['detections'] += add
    return R


def main():
    os.makedirs(OUT, exist_ok=True)
    S = {}
    for sol in ('v16', 'v19'):
        for c in CASES:
            pk = H.make_package(os.path.join(OUT, 'pk_' + c), radar=alter(H.load_radar(), c))
            res = H.run(pk, os.path.join(OUT, f'{sol}_{c}'), sol=sol)
            S[(sol, c)] = H.own_eval(res, KEY, f'{sol}_{c}')
    L = ['# C29 numbers', '', '| version | case | near first alarm m | within 10 % | near coverage conf>=0 by band (0-100/100-200/200-400/400-700/700+) | coverage unchanged | near duplicate frames | near ids | FA s >= 0.3 | verdict |',
         '|---|---|---|---|---|---|---|---|---|---|']
    out = {}
    for sol in ('v16', 'v19'):
        ref = S[(sol, 'clean')]
        a0 = H.first_alarm(ref, 'person_near')
        cov0 = ref['objects']['person_near']['conf>=0']['any_class']['coverage_by_band']
        for c in CASES:
            s = S[(sol, c)]
            o = s['objects']['person_near']['conf>=0']['any_class']
            a = H.first_alarm(s, 'person_near')
            ok_a = a is not None and a0 is not None and abs(a - a0) <= 0.10 * a0
            cov = o['coverage_by_band']
            ok_c = all(cov[b]['share'] >= cov0[b]['share'] - 0.01 for b in cov0 if cov0[b]['n_frames'])
            dup = o['duplicate_frames']
            ok = ok_a and ok_c and dup == 0
            fa = s['false_alarms']['conf>=0.3']['seconds_under_false_alarm']
            out[f'{sol}_{c}'] = dict(first_alarm=a, cov={b: cov[b]['share'] for b in cov}, dup=dup, ids=o['ids'], fa=fa, ok=[ok_a, ok_c, dup == 0])
            L.append(f"| {sol} | {c} | {a} | {ok_a} | {' / '.join(str(cov[b]['share']) for b in cov)} | {ok_c} | {dup} | {','.join(o['ids'])} | {fa} | "
                     f"{('PASS' if ok else 'FAIL') if sol == 'v16' else ('(pass)' if ok else '(fail)')} |")
    json.dump(out, open(os.path.join(OUT, 'c29_numbers.json'), 'w', encoding='utf-8'), indent=1)
    open(os.path.join(OUT, 'c29_report.md'), 'w', encoding='utf-8').write('\n'.join(L) + '\n')
    print('\n'.join(L))


if __name__ == '__main__':
    main()
