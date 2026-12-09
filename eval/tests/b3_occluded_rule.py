"""B3 (#100): how often the 'cannot see' (occluded) rule fires. Pre-registered in eval/out/tests/B3_prereg.md.

  part 1  debug replays (v16, cached segmentation) of the clean ride and scenes A-I: per radar object, frames with a
          camera cue and frames with cues['occluded'] True; each firing names the nearest labelled object in front.
  part 2  scene G + one added radar track (id 35) for G3_behind (s = 824 m): a copy of track 34 (G3_front, s = 820 m)
          with every range +4.0 m. Share of r35's cue frames with occluded True.       Pass mark: >= 0.50
  part 2b (report only) the rule queried directly at G3_behind's range on scene G without the added track.
  part 3  clear-track queries on the clean ride: Z in ZS where the cue exists and no labelled ride object is nearer
          than Z + max(5, 0.03 Z) + 2 m; share with view.occluded(Z) True.              Pass mark: < 0.01
    python eval/tests/b3_occluded_rule.py run      (replays)
    python eval/tests/b3_occluded_rule.py report   (-> runs/tests/B3/b3_report.md, b3_numbers.json)
"""
import copy, json, os, sys
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ride_harness as H

KEY = 'B3'
OUT = os.path.join(H.TESTS_RUNS, KEY)
SYN = os.path.join(H.MAIN, 'eval', 'synth')
SCENES = 'ABCDEFGHI'
ZS = [40, 60, 80, 100, 150, 200, 300, 400, 500, 700]
LAT_MS = 175


def g3_radar():
    R = json.load(open(os.path.join(SYN, 'scenG', 'radar.json')))
    for rep in R:
        add = []
        for d in rep['detections']:
            if d['track_id'] == 34:
                e = dict(d); e['track_id'] = 35; e['range_m'] = round(d['range_m'] + 4.0, 2); add.append(e)
        rep['detections'] += add
    return R


def run():
    os.makedirs(OUT, exist_ok=True)
    H.run(H.make_package(os.path.join(OUT, 'pk_ride')), os.path.join(OUT, 'ride'), debug=True)
    for s in SCENES:
        d = os.path.join(SYN, 'scen' + s)
        H.run(d, os.path.join(OUT, 'scen' + s), seg=os.path.join(d, 'seg'), debug=True)
    pk = H.make_package(os.path.join(OUT, 'pk_scenG_g3'), src=os.path.join(SYN, 'scenG'), radar=g3_radar())
    H.run(pk, os.path.join(OUT, 'scenG_g3'), seg=os.path.join(SYN, 'scenG', 'seg'), debug=True)


def labels_of(case):
    if case.startswith('ride'):
        L = json.load(open(os.path.join(H.ROOT, 'eval', 'labels', 'objects.json'), encoding='utf-8'))['objects']
        return {o['name']: o['s_label_m'] for o in L}, {f"r{o['track']}": o['name'] for o in L if 'track' in o}
    s = case[4]
    d = os.path.join(SYN, 'scen' + s)
    L = json.load(open(os.path.join(d, 'labels.json'), encoding='utf-8'))['objects']
    T = json.load(open(os.path.join(d, 'truth.json'), encoding='utf-8'))
    pos = {o['name']: o['s_label_m'] for o in L}
    tid = {f"r{o['track']}": o['name'] for o in L if 'track' in o}
    for tr in T['tracks']:
        best = min(pos, key=lambda n: abs(pos[n] - tr['s']))
        tid[f"r{tr['tid']}"] = best if abs(pos[best] - tr['s']) < 1.0 else f"phantom@{tr['s']:.0f}"
    if case == 'scenG_g3':
        tid['r35'] = 'G3_behind (added track)'
    return pos, tid


def part1(case):
    D = json.load(open(os.path.join(OUT, case + '.debug.json')))
    pos, tid = labels_of(case)
    per, fires = {}, []
    for fr in D:
        for ob in fr['objects']:
            c = ob['cues']
            if c is None:
                continue
            name = tid.get(ob['id'], ob['id'])
            e = per.setdefault(name, [0, 0]); e[0] += 1
            if c.get('occluded'):
                e[1] += 1
                front = sorted(((ob['s_obj'] - s, n) for n, s in pos.items() if 0.5 < ob['s_obj'] - s < 80), key=lambda x: x[0])
                fires.append(dict(frame=fr['index'], obj=name, range=round(ob['range'], 1),
                                  occluder=(f'{front[0][1]} ({front[0][0]:.1f} m in front)' if front else 'no labelled object in front')))
    return per, fires


def view_at(camera, seg, fr):
    stem = f"{fr['index']:04d}_{fr['time_ms']}"
    lab = np.array(Image.open(os.path.join(seg, 'labels', stem + '.png')))
    rail = np.array(Image.open(os.path.join(seg, 'rail', stem + '.png')))
    return camera.FrameView(lab, rail, fr['v_h'])


def camera_module():
    sys.path.insert(0, H.SOL['v16'])
    import camera
    return camera


def part2b(camera):
    D = json.load(open(os.path.join(OUT, 'scenG.debug.json')))
    seg = os.path.join(SYN, 'scenG', 'seg')
    n = k = 0
    for fr in D:
        if fr['v_h'] is None:
            continue
        Z = 824.0 - H.odo_true(fr['time_ms'] - LAT_MS)
        if Z <= 5:
            continue
        v = view_at(camera, seg, fr)
        if v.cues(Z, []) is None:
            continue
        n += 1; k += bool(v.occluded(Z))
    return n, k


def part3(camera):
    D = json.load(open(os.path.join(OUT, 'ride.debug.json')))
    L = json.load(open(os.path.join(H.ROOT, 'eval', 'labels', 'objects.json'), encoding='utf-8'))['objects']
    S = [o['s_label_m'] for o in L]
    n = k = 0; byZ = {Z: [0, 0] for Z in ZS}; hits = []
    for fr in D:
        if fr['v_h'] is None:
            continue
        oe = H.odo_true(fr['time_ms'] - LAT_MS)
        v = None
        for Z in ZS:
            if any(-2 < s - oe < Z + max(5.0, 0.03 * Z) + 2 for s in S):
                continue
            v = v or view_at(camera, H.RIDE_SEG, fr)
            if v.cues(Z, []) is None:
                continue
            f = bool(v.occluded(Z))
            n += 1; k += f; byZ[Z][0] += 1; byZ[Z][1] += f
            if f:
                hits.append(dict(frame=fr['index'], Z=Z))
    return n, k, byZ, hits


def report():
    camera = camera_module()
    res = {}
    L = ['# B3 numbers (v16, cached segmentation)', '', '## Part 1: occluded cue on radar objects', '',
         '| case | object | cue frames | occluded True | share |', '|---|---|---|---|---|']
    for case in ['ride'] + ['scen' + s for s in SCENES] + ['scenG_g3']:
        per, fires = part1(case)
        res[case] = dict(per=per, fires=fires)
        for name, (a, b) in sorted(per.items()):
            L.append(f'| {case} | {name} | {a} | {b} | {b / a:.3f} |')
    L += ['', '### Firings with the nearest labelled object in front', '']
    for case, r in res.items():
        for f in r['fires']:
            L.append(f"- {case} frame {f['frame']}: {f['obj']} at {f['range']} m; in front: {f['occluder']}")
    a, b = res['scenG_g3']['per'].get('G3_behind (added track)', [0, 0])
    g3 = b / a if a else float('nan')
    n2, k2 = part2b(camera)
    n3, k3, byZ, hits = part3(camera)
    res.update(g3=dict(frames=a, fired=b, share=g3), g3_direct=dict(frames=n2, fired=k2),
               clear=dict(queries=n3, fired=k3, share=k3 / max(1, n3), byZ=byZ, hits=hits))
    L += ['', '## Part 2: G3_behind as a radar object (added track r35)', '',
          f'cue frames {a}, occluded True {b}, share {g3:.3f}; pass mark >= 0.50: **{"PASS" if a and g3 >= 0.5 else "FAIL"}**',
          '', f'Part 2b (report only): rule queried directly at G3_behind on scene G: {k2} of {n2} frames.', '',
          '## Part 3: clear-track queries on the clean ride', '',
          f'queries {n3}, rule fired {k3}, share {k3 / max(1, n3):.4f}; pass mark < 0.01: **{"PASS" if n3 and k3 / n3 < 0.01 else "FAIL"}**', '',
          '| Z m | queries | fired |', '|---|---|---|'] + [f'| {Z} | {q} | {f} |' for Z, (q, f) in byZ.items()]
    json.dump(res, open(os.path.join(OUT, 'b3_numbers.json'), 'w', encoding='utf-8'), indent=1)
    open(os.path.join(OUT, 'b3_report.md'), 'w', encoding='utf-8').write('\n'.join(L) + '\n')
    print('\n'.join(L))


if __name__ == '__main__':
    run() if sys.argv[1] == 'run' else report()
