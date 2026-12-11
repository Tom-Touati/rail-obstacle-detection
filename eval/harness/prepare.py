"""Step 1: list every recording the subset needs (pictures, stored masks, truth) in data/packages/*.json, and put the visible stretch of every
object into subset.json. Nothing is drawn or pasted: only existing recordings are indexed.

    PK=<ride, synth, stress>  TEST=<T1..T6>  RG=<RailGoerl24 pictures>  RGSEG=<its masks>  RGTRUTH=<truth.json>   python prepare.py

Own camera: truth = where the object was pasted (odometer metres) or the hand-made ride labels (eval/labels).
Outside (RailGoerl24): its person boxes, the by-eye boxes and the odometer read from the ballast of v26c. Recordings of a person walking towards
the standing train are played as a drive: one picture = 200 ms, and the distance to the feet is what the odometer counts down (about 1.7 m per
picture, our train's 31 km/h). Their metres are nominal, so pixels are the axis."""
import csv, sys

import numpy as np

from common import *

sys.path.insert(0, os.path.join(REPO, 'solution_v16'))
from tracking import Ego  # noqa: E402  (same odometer as the solution)

H = os.path.expanduser
PK, TEST, RG, RGSEG, RGTRUTH = (H(os.environ.get(k, d)) for k, d in (('PK', '~/v23/pk'), ('TEST', '~/v26/test'), ('RG', '~/harness/rg'), ('RGSEG', '~/v23/main/eval/external/railgoerl24/seg'), ('RGTRUTH', '~/v23/main/eval/external/railgoerl24/truth.json')))
ODD = H(os.environ.get('RGODD', '~/v26/rgodd'))
LAB = os.path.join(REPO, 'eval', 'labels')
F, LAT_MS = 4655.0, 175
# the ride's persons stand right and left of the track centre (read off the pictures 700 and 720)
SIZE = dict(person=(1.75, .55), barrier=(1., 1.3), drum=(.9, .6), block=(.6, .96), tripod=(1.6, 1.), pole=(2., .08), beam=(.15, 3.), branch=(.6, 2.5), box=(.2, .4), gate=(1.3, 4.2))


def own(name, path):
    """ride, scenes A-J and their weather copies, test scenes T1-T6"""
    ego = Ego()
    with open(path + '/ins.csv', newline='') as f:
        for r in csv.DictReader(f): ego.add(r)
    fr = []
    with open(path + '/frames.csv', newline='') as f:
        for r in csv.DictReader(f):
            st = f"{int(r['index']):04d}_{r['time_ms']}"; t = int(r['time_ms'])
            fr.append(dict(i=int(r['index']), t=t, odo=round(ego.odo_at(t), 3), img=f'{path}/frames/{st}.jpg', lab=f'{path}/seg/labels/{st}.png', rail=f'{path}/seg/rail/{st}.png'))
    real = load(LAB + '/objects.json')['objects']; test = name[0] == 'T'; obs = []
    for o in (load(path + '/truth.json')['objects'] if name != 'ride' and not name.startswith('ride__') else []):
        k = o.get('kind', 'person'); cls = 'person' if k.startswith('person') else k; sc = o.get('scale', 1.0); h, w = SIZE[cls]; h = o.get('height_m', h * sc); w = w * h / SIZE[cls][0] if cls != 'beam' else w
        keep = o.get('keep_top') or 1.0
        if o['name'] == 'I_rock': cls = 'rock'
        # wrong plane: everything pasted in scenes A-J except the beams, which really lie on the rails; T1-T6 were made right
        obs.append(dict(name=o['name'], cls=cls, s=o['s'], lat=o['lat'], h=round(h * keep, 3), w=round(w, 3), base=round(h * (1 - keep), 3), k_cam=1.0 if test or cls == 'beam' else round(K_PASTE, 4), hazard=abs(o['lat']) <= 1.0))
    obs += [dict(name=o['name'], cls=o['class'] if o['class'] == 'person' else 'tripod', s=o['s_label_m'], lat={'person_near': .45, 'person_far': -.6}.get(o['name'], 0.), h=1.75 if o['class'] == 'person' else 1.6, w=.55 if o['class'] == 'person' else 1., base=0., k_cam=1.0, hazard=True, real=True) for o in real if o['hazard']]
    return dict(name=name, f=F, frames=fr, ins=path + '/ins.csv', radar=path + '/radar.json', objects=obs, switches=[o['s_label_m'] for o in real if o['class'] == 'turnout'])


def outside(name, rec, stems, D, geo, obs, people=None, switch=False):
    """D = odometer at every picture's exposure"""
    f_ = load(os.path.join(REPO, 'eval/out/cue_refit_geometry.json'))['f_px']; T0 = 1_000_000; tx = T0 + 200 * np.arange(len(stems)) - LAT_MS; D = np.maximum.accumulate(np.asarray(D, float))
    t = np.arange(tx[0] - 400, tx[-1] + 400, 20); k = np.clip(np.searchsorted(tx, t + 10, 'right') - 1, 0, len(tx) - 2); v = np.diff(D)[k] / .2
    ins = [dict(time_ms=int(a), lat_deg=0., lon_deg=0., alt_m=0., heading_deg=0., pitch_deg=0., roll_deg=0., speed_mps=round(float(b), 4)) for a, b in zip(t, v)]
    ego = Ego(); [ego.add(r) for r in ins]; shift = ego.odo_at(int(tx[0])) - D[0]
    p = os.path.join(DATA, 'packages', name + '_ins.json'); save(p, ins); fr = []
    g = lambda kind, st: next((q for q in (f'{RGSEG}/{kind}/{st}.png', f'{ODD}/seg/{kind}/{st}.png') if os.path.exists(q)), None)
    for n, st in enumerate(stems):
        fr.append(dict(i=n, t=int(T0 + 200 * n), odo=round(ego.odo_at(int(T0 + 200 * n)) - shift, 3), img=next(q for q in (f'{RG}/{st}.jpg', f'{ODD}/frames/{st}.jpg') if os.path.exists(q)), lab=g('labels', st), rail=g('rail', st), stem=st, people=(people or {}).get(st, [])))
    geometry = dict(F_PX=f_, F_TIMES_H=f_ * geo['h'], F_FOOT=f_ * (geo['h'] + .09), CAM_H=geo['h'], V_H=geo['v_h'], U_VP=geo['u_vp'], BW_SLOPE=1.70 / geo['h'], DRIFT_MIN_N=10 ** 9, USE_PITCH_ROW=False)
    return dict(name=name, f=f_, frames=fr, ins=p, radar=None, geometry=geometry, anchor=[geo.get('x0', 0.), geo.get('th', 0.)], objects=obs, switches=[], switch_yard=switch, odo_shift=round(shift, 3))


def rg_truth():
    T = {}
    for e in load(RGTRUTH): T.setdefault(e['stem'][:2], []).append(e)
    return T


def walk(name, rec, a, b, first, T, switch=False):
    """pictures a..b of a recording in which the person on our track comes closer from picture `first` on"""
    es = T[rec][a:b + 1]; G = load(os.path.join(REPO, 'eval/out/cue_refit_geometry.json')); f_ = G['f_px']; g = dict(G['scenarios'][es[0]['scenario']]); Z, BH = [], []
    ours = lambda e: max((x['box'] for x in e['boxes'] if x['cls'] == 'person' and x['box'][3] < 716 and abs((x['box'][0] + x['box'][2]) / 2 - g['u_vp']) < 1.0 * max(4, x['box'][3] - g['v_h']) / g['h']), key=lambda x: x[3] - x[1], default=None)
    hv = np.array([(q[3] - q[1], q[3]) for q in map(ours, T[rec]) if q]); w = np.ones(len(hv))          # horizon: the foot row where a person's height shrinks to 0 (the rail band alone puts it about 15 rows too high)
    for _ in range(6):
        A = np.polyfit(hv[:, 0], hv[:, 1], 1, w=w); w = 1 / (1 + ((hv[:, 1] - np.polyval(A, hv[:, 0])) / 2) ** 2)
    box_at = [ours(e) for e in es]; g['v_h'] = round(float(A[1]), 2)
    for q in box_at:
        Z.append(f_ * (g['h'] + .09) / max(3., q[3] - g['v_h']) if q else np.nan); BH.append(q[3] - q[1] if q else 0)
    Z = np.array(Z); k = np.arange(len(Z)); ok = np.isfinite(Z) & (k >= first - a); c = np.polyfit(k[ok], Z[ok], 1, w=1 / Z[ok])          # steady walk: a straight line, near boxes count most
    for _ in range(5):
        r = np.abs(Z[ok] - np.polyval(c, k[ok])) / Z[ok]; c = np.polyfit(k[ok], Z[ok], 1, w=1 / Z[ok] / (1 + (r / .05) ** 2))
    fit = np.polyval(c, k); s = 500.0; D = s - fit; res = (Z[ok] - fit[ok]) / fit[ok]; print(f'{name}: {-c[0]:.2f} m per picture, boxes off the line by {100 * np.median(np.abs(res)):.1f} % (typical), from {fit[ok][0]:.0f} to {fit[ok][-1]:.0f} m')
    h = float(np.median([bh * z / f_ for bh, z, o in zip(BH, fit, ok) if o])); last = int(k[ok].max())
    ob = dict(name=name + '_person', cls='person', s=s, lat=0., h=round(h, 2), w=.55, base=0., k_cam=1., hazard=True, frames=[first - a, last])
    return outside(name, rec, [e['stem'] for e in es], D, dict(g), [ob], switch=switch)


def drive(name, T, objs, switch, parts=None):
    """recordings with a moving train; the odometer was read from the ballast (v26c). Backward runs are played in reverse."""
    O, G, KIND = load(LAB + '/v26c_odometer.json'), load(LAB + '/v26c_geometry.json'), {'box on rail': 'box', 'person lying': 'person'}
    rec = name[2:4]; st, od = O[rec]['stems'], O[rec]['odo']; d = {'11': 1, '13': 1, '54': 1, '55': 1, '57': 1}.get(rec, -1)
    if rec == '57': k = int(np.argmax(od)); st, od = st[:k + 1], od[:k + 1]
    if d < 0: st, od = st[::-1], od[::-1]
    od = [o - od[0] for o in od]; g = G[rec]; f_ = load(os.path.join(REPO, 'eval/out/cue_refit_geometry.json'))['f_px']
    ppl = {e['stem']: [round(f_ * (g['h'] + .09) / max(3., b['box'][3] - g['v_h']), 1) for b in e['boxes']] for e in T[rec]}
    S = dict(bicycle=(1., 1.5), box=(.35, .5), ladder=(.15, 2.), gate=(1.5, 4.), branch=(.45, 1.5), wheelchair=(1., .7), person=(.3, 1.7)); ob = []
    for o in objs:
        c = KIND.get(o['kind'], o['kind']); ob.append(dict(name=f"{name}_{o['kind'].replace(' ', '_')}", cls=c, s=o['s'], lat=0., h=S[c][0], w=S[c][1], base=0., k_cam=1., hazard=True, frames=o['frames']))
    return outside(name, rec, st, od, g, ob, ppl, switch)


def blocked(pk, o, fr):
    """share of the object hidden by nearer pasted objects (straight track, plain rectangles)"""
    z = o['s'] - fr['odo']; box = lambda q, z: (F * (q['lat'] - q['w'] / 2) / z, F * (q['lat'] + q['w'] / 2) / z, 10572 / z - F * (q['base'] + q['h']) / z, 10572 / z - F * q['base'] / z)
    a = box(o, z); G = np.zeros((20, 20), bool); x = np.linspace(a[0], a[1], 20); y = np.linspace(a[2], a[3], 20)
    for q in pk['objects']:
        zq = q['s'] - fr['odo']
        if q is not o and 3 < zq < z:
            b = box(q, zq); G |= ((y >= b[2]) & (y <= b[3]))[:, None] & ((x >= b[0]) & (x <= b[1]))[None, :]
    return float(G.mean())


def stretches(ix):
    out = []
    for i in ix:
        if out and i == out[-1][1] + 1: out[-1][1] = i
        else: out.append([i, i])
    return out


def main():
    S = subset(); T = rg_truth(); names = sorted({q['package'] for q in S['sequences']} | {g['package'] for g in S['segments']}); dev, chk = load(LAB + '/v26c_objects_dev.json'), load(LAB + '/v26c_objects_check.json')
    for n in names:
        if n == 'rg02': p = walk(n, '02', 82, 157, 103, T)
        elif n == 'rg05': p = walk(n, '05', 110, 200, 147, T)
        elif n == 'rg15': p = walk(n, '15', 5, 51, 26, T, switch=True)
        elif n[:2] == 'rg': p = drive(n, T, {**dev, **chk}.get(n[2:], []) if n != 'rg57a' else chk['57a'], n in ('rg11', 'rg12', 'rg13', 'rg14'))
        else: p = own(n, f'{TEST}/{n}' if n[0] == 'T' else f'{PK}/ride' if n == 'ride' else f"{PK}/{'stress' if '__' in n else 'synth'}/{n}")
        save(os.path.join(DATA, 'packages', n + '.json'), p)
    for q in S['sequences']:
        pk = package(q['package']); o = next(x for x in pk['objects'] if x['name'] == q['object']); vis, bl = [], []; a, b = o.get('frames', [0, 10 ** 9]); near = CFG['near_m'] * pk['f'] / F
        for n, fr in enumerate(pk['frames']):
            z = dist(pk, o, fr)
            if z < near or px(o, z, pk['f']) < CFG['first_px'] or (pk['radar'] is None and (n < a if o['cls'] == 'person' else n < q.get('first', 0))): continue
            (bl if pk['radar'] and blocked(pk, o, fr) >= .5 else vis).append(n)
        z = lambda n: round(dist(pk, o, pk['frames'][n]), 1); q.update(visible=stretches(vis), visible_m=[z(vis[0]), z(vis[-1])], visible_px=[round(px(o, z(vis[0]), pk['f']), 1), round(px(o, z(vis[-1]), pk['f']), 1)], blocked=[[z(i), z(j)] for i, j in stretches(bl)], size_m=o['h'])
        print(f"{q['id']:22s} {q['class']:8s} visible {q['visible_m']} m {q['visible_px']} px, pictures {q['visible']}, blocked {q['blocked']}")
    with open(os.path.join(HERE, 'subset.json'), 'w', encoding='utf-8', newline='\n') as f:
        f.write('{\n "note": ' + json.dumps(S['note'], ensure_ascii=False) + ',\n "sequences": [\n  ' + ',\n  '.join(json.dumps(q, ensure_ascii=False) for q in S['sequences']) + '\n ],\n "segments": [\n  ' + ',\n  '.join(json.dumps(q, ensure_ascii=False) for q in S['segments']) + '\n ]\n}\n')


if __name__ == '__main__':
    main()
