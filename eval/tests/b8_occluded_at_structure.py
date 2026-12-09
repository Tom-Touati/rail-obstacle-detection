"""B8 (#111): a person at a mapped structure (scenario A, cached segmentation). Pre-registered in
eval/out/tests/B8_prereg.md.

Scenario A unchanged (eval/synth/scenA: pasted P1 at s = 600 m, fully visible, radar track 11; P2 at s = 820 m with
only its top 40 % visible (lower part hidden), track 12 stale below 350 m). Instead of moving a person (which would
need re-segmentation on the GPU), a fictitious mapped bridge is added to a copy of the solution's osm_infra.json
3.0 m beyond the person (s = 603 m or 823 m), at the INS position where the true odometer equals that s (the method of
runs/map_penalty/run.py 'fakemap'). Cases: nomap-change (control), bridge@P1, bridge@P2; versions v16 and v18 (A1 fix,
PR #106).
Marks: the person next to the bridge is alarmed (row within max(5 m, 3 %) of it at confidence >= 0.3, any class)
by 200 m ahead: own_eval first-alarm range >= 200 m. P1 is the issue's case; P2 (the hidden one) is a second mark.
    python eval/tests/b8_occluded_at_structure.py
"""
import json, os, shutil, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ride_harness as H

KEY = 'B8'
OUT = os.path.join(H.TESTS_RUNS, KEY)
SCEN = os.path.join(H.MAIN, 'eval', 'synth', 'scenA')
CASES = {'control': None, 'bridge_P1': 603.0, 'bridge_P2': 823.0}


def solution(ver, s):
    dst = os.path.join(OUT, f'sol_{ver}_{"none" if s is None else int(s)}')
    if os.path.exists(dst):
        shutil.rmtree(dst)
    shutil.copytree(H.SOL[ver], dst, ignore=shutil.ignore_patterns('__pycache__'))
    if s is not None:
        sys.path.insert(0, os.path.join(H.ROOT, 'tools', 'dashboard'))
        from build_data import load_ins
        ins = load_ins()[0]
        T, O = np.array(ins['t'], float), np.array(ins['odo'], float)
        t = float(np.interp(s, O, T))
        m = json.load(open(os.path.join(dst, 'osm_infra.json'), encoding='utf-8'))
        m['features'].append(dict(kind='bridge', osm_id=-int(s), tags={'note': f'fictitious (test B8), odometer {s:.0f} m'},
                                  lat=float(np.interp(t, T, np.array(ins['lat_deg'] if 'lat_deg' in ins else ins['lat'], float))),
                                  lon=float(np.interp(t, T, np.array(ins['lon_deg'] if 'lon_deg' in ins else ins['lon'], float)))))
        json.dump(m, open(os.path.join(dst, 'osm_infra.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    return dst


def main():
    os.makedirs(OUT, exist_ok=True)
    labels = os.path.join(SCEN, 'labels.json')
    res = {}
    L = ['# B8 numbers (scenario A, cached segmentation)', '',
         '| version | case | P1 first row / first alarm / first person m | P2 same | known_infra frames of the person next to the bridge | mark |',
         '|---|---|---|---|---|---|']
    for ver in ('v16', 'v18'):
        for case, s in CASES.items():
            sol = solution(ver, s)
            stem = os.path.join(OUT, f'{ver}_{case}')
            csvp = H.run(SCEN, stem, seg=os.path.join(SCEN, 'seg'), sol=sol, debug=True)
            S = H.own_eval(csvp, KEY, f'{ver}_{case}', labels=labels)
            g = lambda n: (H.first_alarm(S, n, 'conf>=0'), H.first_alarm(S, n), H.first_alarm(S, n, 'conf>=0.3', 'as_person'))
            p1, p2 = g('P1'), g('P2')
            D = json.load(open(stem + '.debug.json'))
            tid = {'bridge_P1': 'r11', 'bridge_P2': 'r12'}.get(case)
            ki = sum(1 for fr in D for ob in fr['objects'] if ob['id'] == tid and ob['known_infra']) if tid else 0
            mark = '-'
            if case != 'control':
                fa = p1[1] if case == 'bridge_P1' else p2[1]
                ok = fa is not None and fa >= 200.0
                mark = ('PASS' if ok else 'FAIL') + ('' if ver == 'v16' else ' (v18)')
            res[f'{ver}_{case}'] = dict(P1=p1, P2=p2, known_infra_frames=ki, mark=mark)
            L.append(f'| {ver} | {case} | {p1[0]} / {p1[1]} / {p1[2]} | {p2[0]} / {p2[1]} / {p2[2]} | {ki} | {mark} |')
            print(L[-1], flush=True)
    json.dump(res, open(os.path.join(OUT, 'b8_numbers.json'), 'w', encoding='utf-8'), indent=1)
    open(os.path.join(OUT, 'b8_report.md'), 'w', encoding='utf-8').write('\n'.join(L) + '\n')


if __name__ == '__main__':
    main()
