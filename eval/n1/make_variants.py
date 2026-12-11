"""N1 variants: an existing synthetic scene (frames and masks unchanged, linked) plus ONE false radar echo at a still place behind a person.
The echo is a copy of what the radar did for a real still object at the same range (dropouts, range noise, strength), as in eval/inject_synth2.py.
    python eval/n1/make_variants.py <dir with scenA..J> <ride package> <out dir>"""
import json, os, shutil, sys
import numpy as np
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')); sys.path.insert(0, os.path.join(ROOT, 'tools', 'dashboard'))
from build_data import load_ins
# name: scene, person in front, its place (m), metres behind, real radar track copied, half, tracks removed from the scene (its own phantom)
V = [('A20', 'scenA', 'P1', 600.0, 20, 3, 'DEV', (13,)), ('A60', 'scenA', 'P1', 600.0, 60, 2, 'DEV', (13,)), ('G100', 'scenG', 'G1_person', 560.0, 100, 3, 'DEV', ()),
     ('G80', 'scenG', 'G3_front', 820.0, 80, 2, 'DEV', ()), ('E120', 'scenE', 'E_person', 640.0, 120, 3, 'DEV', ()),
     ('F40', 'scenF', 'R2_person_a', 593.5, 40, 2, 'CHECK', ()), ('F100', 'scenF', 'R1_person_a', 766.9, 100, 3, 'CHECK', ()), ('B80', 'scenB', 'P3 (no radar)', 650.0, 80, 2, 'CHECK', ()),
     ('B30', 'scenB', 'P4', 780.0, 30, 3, 'CHECK', ()), ('I60', 'scenI', 'I_child', 800.0, 60, 2, 'CHECK', ())]
# N9 (plan amendment 1): the echo stands in FRONT of the person
V += [('Af60', 'scenA', 'P1', 600.0, -60, 2, 'DEV9', (13,)), ('Ef50', 'scenE', 'E_person', 640.0, -50, 3, 'DEV9', ()), ('Gf30', 'scenG', 'G3_front', 820.0, -30, 2, 'DEV9', ()),
      ('Ff50', 'scenF', 'R1_person_a', 766.9, -50, 3, 'CHECK9', ()), ('Bf40', 'scenB', 'P4', 780.0, -40, 2, 'CHECK9', ()), ('If50', 'scenI', 'I_child', 800.0, -50, 3, 'CHECK9', ())]
# check asked for by the coordinator: a real person stands ON a switch. The person's own radar track is replaced by a copy of what the radar did for switch 2 (track 2),
# and a false echo 30 m behind tries to take the body.
SW = [('SA', 'scenA', 'P1', 600.0, 30, 3, 'SWITCH', (11, 13)), ('SG', 'scenG', 'G1_person', 560.0, 30, 3, 'SWITCH', (31, 32)), ('SF', 'scenF', 'R2_person_a', 593.5, 30, 3, 'SWITCH', (42,)), ('SI', 'scenI', 'I_child', 800.0, 30, 3, 'SWITCH', (56,))]
TID = 70


def plant(reps, S, s, tid):
    last, n, t0 = None, 0, None; Z0 = np.array([x[0] for x in S])
    for r in reps:
        Z = s - odo(r['time_ms'])
        if Z > Z0.max() or Z < 1: continue
        _, meas, rcs, res = S[int(np.argmin(abs(Z0 - Z)))]
        if not meas:
            if last: r['detections'].append(dict(last))
            continue
        n += 1; t0 = t0 or r['time_ms']
        last = dict(track_id=tid, range_m=round(Z + res, 2), rcs_dbsm=round(rcs, 2), detected_count=n, track_age_s=round((r['time_ms'] - t0) / 1000, 2), last_update_time_ms=r['time_ms']); r['detections'].append(last)
    return n


if __name__ == '__main__':
    syn, ride, out = sys.argv[1:4]
    ins, *_ = load_ins(); T, O = np.array(ins['t'], float), np.array(ins['odo']); odo = lambda t: float(np.interp(t, T, O))
    R = json.load(open(os.path.join(ride, 'radar.json'))); src = {}
    for tid in {v[5] for v in V + SW} | {2}:
        m = {d['last_update_time_ms']: d['range_m'] for r in R for d in r['detections'] if d['track_id'] == tid}
        s0 = float(np.median([x + odo(t) for t, x in m.items()]))
        src[tid] = [(s0 - odo(r['time_ms']), d['last_update_time_ms'] == r['time_ms'], d['rcs_dbsm'], d['range_m'] + odo(d['last_update_time_ms']) - s0) for r in R for d in r['detections'] if d['track_id'] == tid]
    for name, scen, who, sp, gap, tid, half, drop in V + SW:
        d, b = os.path.join(out, name), os.path.join(syn, scen); os.makedirs(d, exist_ok=True)
        for f in ('frames', 'seg'):
            if not os.path.islink(os.path.join(d, f)): os.symlink(os.path.abspath(os.path.join(b, f)), os.path.join(d, f))
        for f in ('frames.csv', 'ins.csv'): shutil.copy(os.path.join(b, f), d)
        reps = json.load(open(os.path.join(b, 'radar.json'))); s = sp + gap
        for r in reps: r['detections'] = [x for x in r['detections'] if x['track_id'] not in drop]
        n = plant(reps, src[tid], s, TID)
        if half == 'SWITCH': plant(reps, src[2], sp, TID + 1)
        json.dump(reps, open(os.path.join(d, 'radar.json'), 'w'), indent=0)
        L = json.load(open(os.path.join(b, 'labels.json')))['objects']; L = [o for o in L if o['class'] != 'phantom']
        L.append(dict(name='echo', s_label_m=s, **{'class': 'phantom'}, hazard=False, behind=who)); json.dump(dict(objects=L, half=half, gap=gap, behind=who, scene=scen), open(os.path.join(d, 'labels.json'), 'w'), indent=1)
        print(name, scen, half, f'echo at {s:.0f} m, {gap} m behind {who}, {n} measurements')
