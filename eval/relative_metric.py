"""How early do we notice an object, relative to when it COULD be noticed? (exploration; our own labels only)

Reference points per object: radar = first radar echo within the matching gate; visible = object is >= 10 px tall;
recognisable = >= 14 px tall (the smallest size at which the solution may say 'person'). Ours = first steady (4 of 5 frames)
report / alarm (>= 0.3) / 'person' alarm. Share used = our range / reference range. Occlusion is NOT modelled.
    python eval/relative_metric.py      -> runs/relative_metric/{table.json,grid.png}
"""
import csv, json, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
PKG = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, os.path.join(PKG, 'tools', 'dashboard')); sys.path.insert(0, os.path.join(PKG, 'solution'))
from build_data import load_ins  # noqa: E402
import params as P  # noqa: E402
ins, *_ = load_ins(); TI, ODO = np.array(ins['t'], float), np.array(ins['odo'])
KH = dict(person_a=1.75, person_b=1.75, barrier=1.0, tripod=1.6, block=.6, drum=.9, pole=2., beam=.15, branch=.6, box=.2)
gate = lambda r: max(5., .03 * r)


def steady(ok):
    for i in range(len(ok) - 4):
        if ok[i] and sum(ok[i:i + 5]) >= 4:
            return i
    return None


def scene(name, pkg, res, objs):
    fr = list(csv.DictReader(open(os.path.join(pkg, 'frames.csv'), encoding='utf-8')))
    t = np.array([int(f['time_ms']) for f in fr]); odo = np.interp(t, TI, ODO)
    rows = {}
    for r in csv.DictReader(open(res, encoding='utf-8')):
        rows.setdefault(int(r['time_ms']), []).append((float(r['range_m']), float(r['confidence']), r['class']))
    radar = json.load(open(os.path.join(pkg, 'radar.json')))
    out = []
    S = [o['s'] for o in objs]
    for o in objs:
        Z = o['s'] - odo; hp = P.F_PX * o['h'] / np.maximum(Z, 1)
        M = []
        for k, tk in enumerate(t):
            m = [r for r in rows.get(int(tk), []) if Z[k] > 0 and abs(r[0] - Z[k]) <= gate(Z[k])
                 and abs(r[0] - Z[k]) <= min(abs(r[0] - (s - odo[k])) for s in S) + 1e-6]
            M.append(m)
        rr = None
        for rep in radar:
            z = o['s'] - np.interp(rep['time_ms'], TI, ODO)
            if z > 0 and any(abs(d['range_m'] - z) <= min(gate(z), 8) and
                             abs(d['range_m'] - z) <= min(abs(d['range_m'] - z - (s - o['s'])) for s in S) + 1e-6 for d in rep['detections']):
                rr = int(min(np.searchsorted(t, rep['time_ms']), len(t) - 1)); break
        px = lambda n: int(np.argmax(hp >= n)) if (hp >= n).any() else None
        ev = dict(radar=rr, visible=px(10), recognisable=px(14), report=steady([bool(m) for m in M]),
                  alarm=steady([any(r[1] >= .3 for r in m) for m in M]),
                  person=steady([any(r[1] >= .3 and r[2] == 'person' for r in m) for m in M]) if o['person'] else None)
        out.append(dict(scene=name, name=o['name'], person=o['person'], h=o['h'], lat=o.get('lat', 0.), s=o['s'], pkg=pkg, files=[f['file'] for f in fr],
                        ev=ev, Z={k: (None if v is None else round(float(Z[v]), 0)) for k, v in ev.items()},
                        sec={k: (None if v is None else round((t[v] - t[0]) / 1000., 1)) for k, v in ev.items()}, Zall=Z))
    return out


def main():
    A = []
    lab = json.load(open(os.path.join(PKG, 'eval/labels/objects.json'), encoding='utf-8'))['objects']
    H = dict(person_near=1.7, person_far=1.7, tripod=1.6)
    A += scene('ride', PKG, os.path.join(PKG, 'results.csv'), [dict(name=o['name'], s=o['s_label_m'], h=H.get(o['name'], .3), person=o['class'] == 'person') for o in lab])
    for c in 'ABCDEFGHIJ':
        d = os.path.join(PKG, 'eval/synth/scen' + c); tr = json.load(open(d + '/truth.json', encoding='utf-8'))['objects']
        A += scene(c, d, os.path.join(PKG, f'runs/error_explorer/res/v16__scen{c}.csv'),
                   [dict(name=o['name'], s=o['s'], lat=o['lat'], h=KH.get(o.get('kind', 'person_a')) * o.get('scale', 1.), person=o.get('kind', 'person_a').startswith('person')) for o in tr])
    A = [a for a in A if not a['name'].startswith('turnout')]
    print(f"{'object':22}{'h':>5} " + ''.join(f'{k:>13}' for k in ('radar', 'visible', 'recognisable', 'report', 'alarm', 'person')) + '  alarm/visible alarm/radar')
    for a in A:
        z = a['Z']; q = lambda x, y: f'{z[x] / z[y]:.2f}' if z[x] and z[y] else '-'
        print(f"{a['scene'] + ' ' + a['name']:22}{a['h']:5.2f} " + ''.join(f'{str(z[k]):>13}' for k in z), q('alarm', 'visible').rjust(10), q('alarm', 'radar').rjust(10), 's:', a['sec'], 'lat', a['lat'])
    os.makedirs(os.path.join(PKG, 'runs/relative_metric'), exist_ok=True)
    json.dump([{k: v for k, v in a.items() if k not in ('pkg', 'files', 'Zall')} for a in A], open(os.path.join(PKG, 'runs/relative_metric/table.json'), 'w', encoding='utf-8'), indent=1)
    return A


if __name__ == '__main__':
    main()
