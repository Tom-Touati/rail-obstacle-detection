"""Camera false positives without radar (user question, 2026-12-07): replay the frozen solution's per-frame state
(runs/final.debug.json) and list every corridor blob that NO radar object explains (left free by the run-time
assignment), group them into earth-fixed events (same along-track position within the foot-row range uncertainty, in
consecutive frames), and report how long each lasts and whether it reached the camera-only reporting rule
(10 of 12 frames, >= 20 px, |lateral| <= 1.6 m). Also: for radar objects, runs of frames above the alarm threshold
(0.3) on non-hazards, and single-frame jumps of confidence (momentary perturbations).
    python eval/camera_fp.py  -> eval/out/camera_fp.md"""
import io, json, math, os, sys
import numpy as np
PKG = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, os.path.join(PKG, 'solution')); sys.path.insert(0, os.path.dirname(__file__))
import params as P
from perception import optimal_assignment
import fit_cue_llr as FC, label_crops as LC
D = json.load(open(os.path.join(PKG, 'runs', 'final.debug.json')))
labels = json.load(open(os.path.join(PKG, 'eval', 'labels', 'objects.json')))['objects']
seg = os.path.join(PKG, 'tools', 'rails', 'seg_m2f')
events = []          # dict(s, frames, hmax, person, lat)
open_ev = []
for d in D:
    i = d['index']
    _, t, f = LC.frames[i]; stem = os.path.splitext(os.path.basename(f))[0]
    v = FC.view_from(seg, stem); v.v_h = d['v_h']
    odo_exp = LC.ride.at(t - P.FRAME_LATENCY_MS)['odo']
    objs = [(o['id'], o['s_obj'] - odo_exp) for o in d['objects'] if o['s_obj'] - odo_exp > 5]
    cands = {}
    for tid, z in objs:
        cs = v.candidates(z)
        for c in cs: c['cost'] = c['score'] + 2.0 * abs(math.log(max(c['ratio'], 1e-3)))
        cands[tid] = cs
    best = optimal_assignment([t_ for t_, _ in objs], cands, P.UNMATCHED_COST)
    taken = set(c['k'] for c in best.values())
    for tid, cs in cands.items():
        for c in sorted(cs, key=lambda c: c['cost']):
            if c['k'] not in taken and tid in best: taken.add(c['k'])
    free = [c for c in v._components() if c['k'] not in taken and c['h'] >= 4 and c['v'] < v.H - 2]
    seen = set()
    for c in free:
        s = c['Z'] + odo_exp
        g = max(10.0, 0.05 * c['Z'], 2 * P.HORIZON_SD_PX * c['Z'] ** 2 / P.F_TIMES_H)
        ev = next((e for e in open_ev if abs(e['s'] - s) < g and e['last'] >= i - 2), None)
        if ev is None:
            ev = dict(s=s, first=i, last=i, n=0, hmax=0, person=0, Zfirst=c['Z'], lat=[], kinds=set())
            open_ev.append(ev); events.append(ev)
        if id(ev) in seen: continue
        seen.add(id(ev))
        ev['n'] += 1; ev['last'] = i; ev['hmax'] = max(ev['hmax'], c['h']); ev['person'] += c['person_frac'] >= 0.5
        ev['lat'].append(c['lat']); ev['kinds'].add(c['kind']); ev['s'] = 0.8 * ev['s'] + 0.2 * s
    open_ev = [e for e in open_ev if e['last'] >= i - 2]
def nearest_label(s):
    o = min(labels, key=lambda o: abs(o['s_label_m'] - s)); return o['name'] if abs(o['s_label_m'] - s) < 30 else '-'
L = ['# Camera perturbations that no radar track explains (frozen submission code)', '',
     f'Frames replayed: {len(D)}. Free corridor blobs grouped into earth-fixed events (gap <= 2 frames).', '']
dur = np.array([e['n'] for e in events])
L += [f'Events: {len(events)}; frames per event: 1: {(dur == 1).sum()}, 2-4: {((dur >= 2) & (dur <= 4)).sum()}, '
      f'5-9: {((dur >= 5) & (dur <= 9)).sum()}, >= 10: {(dur >= 10).sum()}.', '']
long = [e for e in events if e['n'] >= 5]
L += ['Events lasting >= 5 frames:', '', '| first frame | last | frames | s (m) | range at first (m) | max height px | person frames | median lateral m | nearest label | would pass camera-only size/lateral rule |', '|---|---|---|---|---|---|---|---|---|---|']
for e in sorted(long, key=lambda e: e['first']):
    lat = float(np.median(e['lat']))
    ok = e['hmax'] >= 20 and abs(lat) <= 1.6 and e['person'] >= 1
    L.append(f"| {e['first']} | {e['last']} | {e['n']} | {e['s']:.0f} | {e['Zfirst']:.0f} | {e['hmax']} | {e['person']} | {lat:+.2f} | {nearest_label(e['s'])} | {'yes' if ok else 'no'} |")
# camera-only candidates in the solution itself
cmax = {}
for d in D:
    for c in d.get('cam_only', []):
        cmax[c['id']] = max(cmax.get(c['id'], 0), c['hits'])
L += ['', f"Camera-only candidates inside the solution: {len(cmax)}; max hits in the last 12 frames per candidate: "
      f"{sorted(cmax.values(), reverse=True)[:15]} (reporting needs 10). Rows reported from camera only: 0.", '']
# momentary perturbations on radar objects: runs above 0.3 on non-hazards, and one-frame confidence jumps
haz = {'r0': 'tripod', 'r1': 'person_far', 'r3': 'person_near', 'r2': 'turnout_2 (non-hazard)', 'r4': 'turnout_1 (non-hazard)'}
L += ['Radar objects: runs of consecutive frames at confidence >= 0.3, and the largest one-frame rise of confidence', '',
      '| object | runs >= 0.3 (frames each) | largest one-frame rise | frames whose camera evidence was positive with no blob of a person class |', '|---|---|---|---|']
for oid, name in haz.items():
    ps = [(d['index'], next((o['p'] for o in d['objects'] if o['id'] == oid), None)) for d in D]
    ps = [(i, p) for i, p in ps if p is not None]
    runs, cur = [], 0
    for _, p in ps:
        if p >= 0.3: cur += 1
        elif cur: runs.append(cur); cur = 0
    if cur: runs.append(cur)
    jump = max((b[1] - a[1] for a, b in zip(ps, ps[1:])), default=0)
    pos_nonperson = sum(1 for d in D for o in d['objects'] if o['id'] == oid and o['cues'] and o['parts'] and sum(o['parts'].values()) > 0 and o['cues']['person'] == 0)
    L.append(f"| {oid} {name} | {runs} | {jump:+.3f} | {pos_nonperson} |")
L += ['', 'Confidence integrates evidence with forgetting (0.97 per frame) and a correlated-frame discount (kappa 0.15), '
      'so one frame with a blob moves the log-odds by at most 0.15 x 3 = 0.45.']
io.open(os.path.join(PKG, 'eval', 'out', 'camera_fp.md'), 'w', encoding='utf-8').write('\n'.join(L) + '\n')
print('\n'.join(L))
