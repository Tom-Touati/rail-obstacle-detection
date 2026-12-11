"""Step 2 judging set: real recordings only -> data/packages/*.json and real.json.   (same environment variables as prepare.py)
  ride      our own ride, whole system (radar + camera). Developed on: DEV.
  walks     RailGoerl24, a person walks towards the standing train; played as a drive (prepare.walk)
  drives    RailGoerl24 recordings with a moving train; odometer from the ballast (v26c)
  static    RailGoerl24, standing train, persons at nominal 10 / 40 / 80 m; one distance per picture, from the foot row
RailGoerl24 has no radar: these judge the CAMERA path only. Distances are given as our lens's equivalent (same pixels).
DEV / HELD-OUT by recording. HELD-OUT = recordings that no earlier step opened (walks 02, 15, 37 and five standing clips) or opened once
for a check only (43 lying person, 47 person beside the track); the children's clips have no usable rail geometry, so their horizon is fitted
from the boxes like the walks."""
import collections

import prepare as PR
from prepare import *

G = load(os.path.join(REPO, 'eval/out/cue_refit_geometry.json')); FX = G['f_px']; VH_FIX = 15.0     # the rail band puts the horizon 12-18 rows too high (walks 02, 05, 15)


def on_track(g, b):
    return b['cls'] == 'person' and b['box'][3] < 716 and abs((b['box'][0] + b['box'][2]) / 2 - g['u_vp']) < 1.0 * max(4, b['box'][3] - g['v_h']) / g['h']


def feet(g, e):
    return [round(FX * (g['h'] + .09) / max(3., b['box'][3] - g['v_h']), 1) for b in e['boxes'] if b['box'][3] < 716]


def static(name, rec, T, broken=False):
    es = T[rec]; g = dict(G['scenarios'][es[0]['scenario']]); band = dict(g)
    if broken:                                     # band of two tracks: camera height of the family, horizon from the boxes
        g['h'] = 2.6; hv = np.array([(b['box'][3] - b['box'][1], b['box'][3]) for e in es for b in e['boxes'] if on_track(band, b)]); A = np.polyfit(hv[:, 0], hv[:, 1], 1); g['v_h'] = float(A[1])
    else: g['v_h'] += VH_FIX
    z = {}
    for n, e in enumerate(es):
        q = max((b['box'] for b in e['boxes'] if on_track(band, b)), key=lambda x: x[3] - x[1], default=None)
        if q is not None and q[3] - g['v_h'] > 3: z[str(n)] = round(FX * (g['h'] + .09) / (q[3] - g['v_h']), 2)
    ob = dict(name=name + '_person', cls='person', s=0., lat=0., h=1.75, w=.55, base=0., k_cam=1., hazard=True, z=z)
    return outside(name, rec, [e['stem'] for e in es], np.zeros(len(es)), g, [ob], {e['stem']: feet(g, e) for e in es})


def add_people(p, T, rec):
    g = {**G['scenarios'][T[rec][0]['scenario']], 'h': p['geometry']['CAM_H'], 'v_h': p['geometry']['V_H']}; E = {e['stem']: e for e in T[rec]}
    for f in p['frames']: f['people'] = feet(g, E[f['stem']])
    return p


WALKS = {'rg05a': ('05', 0, 62, 13, 'DEV'), 'rg05b': ('05', 62, 110, 65, 'DEV'), 'rg05c': ('05', 110, 200, 147, 'DEV'), 'rg60': ('60', 0, 66, 1, 'DEV'),
         'rg02a': ('02', 0, 70, 8, 'HELD'), 'rg02b': ('02', 82, 157, 103, 'HELD'), 'rg15': ('15', 5, 51, 26, 'HELD'), 'rg37': ('37', 0, 50, 3, 'HELD')}
DRIVES = {'rg11': ('DEV', 'switch'), 'rg12': ('DEV', 'switch'), 'rg13': ('DEV', 'switch'), 'rg14': ('DEV', 'switch'), 'rg46': ('DEV', 'straight'), 'rg48': ('DEV', 'straight'),
          'rg57a': ('DEV', 'curve'), 'rg54': ('DEV', 'curve'), 'rg55': ('DEV', 'straight'), 'rg43': ('HELD', 'curve'), 'rg47': ('HELD', 'straight')}
STATIC = {r: 'DEV' for r in '17 18 20 21 23 24 26 27 29 30 32 33 35 36'.split()}
STATIC.update({r: 'HELD' for r in '19 22 25 28 31 34 38 39 40 41'.split()})
LIGHT = {'15': 'dusk', '13': 'dusk', '14': 'dusk', '12': 'dusk'}


def main():
    T = rg_truth(); dev, chk = load(LAB + '/v26c_objects_dev.json'), load(LAB + '/v26c_objects_check.json'); objs = {**dev, **chk}; Q, SEG, ST = [], [], []
    for n, (rec, a, b, first, sp) in WALKS.items():
        p = add_people(walk(n, rec, a, b, first, T, switch=rec in ('15',)), T, rec); save(os.path.join(DATA, 'packages', n + '.json'), p)
        Q.append(dict(id=n + '_person', package=n, object=n + '_person', **{'class': 'person'}, light=LIGHT.get(rec, 'day'), zone='switch' if rec == '15' else 'straight', split=sp, source='walk'))
        SEG.append(dict(package=n, frames=[0, len(p['frames']) - 1], split=sp))
    for n, (sp, zone) in DRIVES.items():
        rec = n[2:4]; o = objs.get(n[2:]) or objs.get(rec) or []
        if n in ('rg54', 'rg55', 'rg47'): o = []
        p = drive(n, T, o, zone == 'switch'); save(os.path.join(DATA, 'packages', n + '.json'), p)
        for x in p['objects']:
            c = 'person' if x['cls'] == 'person' else x['cls']; Q.append(dict(id=x['name'], package=n, object=x['name'], **{'class': c}, light=LIGHT.get(rec, 'day'), zone=zone, split=sp, source='drive', **({'first': 110} if n == 'rg57a' else {})))      # the gate: first seen by eye in picture 110
        SEG.append(dict(package=n, frames=[0, len(p['frames']) - 1], split=sp))
    for rec, sp in STATIC.items():
        n = 'rgs' + rec; p = static(n, rec, T, broken=not G['scenarios'][T[rec][0]['scenario']]['clean']); save(os.path.join(DATA, 'packages', n + '.json'), p)
        ST.append(dict(id=n, package=n, object=n + '_person', scenario=T[rec][0]['scenario'], split=sp, children=int(rec) >= 38, geometry='from boxes' if int(rec) >= 38 else 'band + 15 rows'))
        SEG.append(dict(package=n, frames=[0, len(p['frames']) - 1], split=sp))
    p = own('ride', f'{PK}/ride'); save(os.path.join(DATA, 'packages', 'ride.json'), p)
    for o in ('person_near', 'person_far', 'tripod'): Q.append(dict(id='ride_' + o, package='ride', object=o, **{'class': 'person' if o != 'tripod' else 'tripod'}, light='day', zone='switch', split='RIDE', source='ride'))
    SEG += [dict(package='ride', frames=[60, 399], split='RIDE'), dict(package='ride', frames=[440, 700], split='RIDE')]
    S = dict(note='Real recordings only. RIDE = our ride, whole system, developed on. DEV / HELD = RailGoerl24 by recording, camera path only.', sequences=Q, static=ST, segments=SEG)
    json.dump(S, open(os.path.join(HERE, 'real.json'), 'w', encoding='utf-8'))
    os.environ['HARNESS_SET'] = 'real'; PR.subset = lambda: S
    for q in Q:                                    # visible stretches, as in prepare.py
        pk = package(q['package']); o = next(x for x in pk['objects'] if x['name'] == q['object']); vis = []; a = o.get('frames', [0, 0])[0] if q['source'] == 'walk' else 0; near = CFG['near_m'] * pk['f'] / F
        for k, fr in enumerate(pk['frames']):
            z = dist(pk, o, fr)
            if z is None or z < near or px(o, z, pk['f']) < CFG['first_px'] or k < max(a, q.get('first', 0)): continue
            vis.append(k)
        zz = lambda k: round(dist(pk, o, pk['frames'][k]), 1); q.update(visible=stretches(vis), visible_m=[zz(vis[0]), zz(vis[-1])] if vis else None, blocked=[])
        print(f"{q['id']:24s} {q['split']:5s} {q['class']:10s} visible {q['visible_m']} (RG m), pictures {q['visible']}")
    with open(os.path.join(HERE, 'real.json'), 'w', encoding='utf-8', newline='\n') as f:
        f.write('{\n "note": ' + json.dumps(S['note']) + ',\n' + ',\n'.join(f' "{k}": [\n  ' + ',\n  '.join(json.dumps(q) for q in S[k]) + '\n ]' for k in ('sequences', 'static', 'segments')) + '\n}\n')


if __name__ == '__main__':
    main()
