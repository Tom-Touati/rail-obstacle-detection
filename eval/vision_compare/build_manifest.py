"""Step (a): build the sample manifests for the vision-model comparison (eval/out/vision_compare_prereg.md).
Rule-based and deterministic, from labels and cached Mask2Former rail masks only. No model output is read here.

    python eval/vision_compare/build_manifest.py
writes eval/vision_compare/manifest/
    images.json   every image the server runs (id, source file, dataset, split, f_px, order key)   -> shipped
    probes.json   probe boxes + VLM crops (hazard / clear / structure)                             -> shipped
    gt.json       local-only scoring truth: GT boxes with group/Z/lat/truncation, corridor rows per image
"""
import csv, hashlib, json, math, os, sys
from collections import Counter

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
OUT = os.path.join(HERE, 'manifest')
sys.path.insert(0, os.path.join(ROOT, 'eval', 'external'))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'dashboard'))
import osdar_geom as G  # noqa: E402

H, W = 720, 1280
CORR_HALF_M = 2.5            # ego corridor half width (metric 4 / probes)
PROBE_H_M = 2.0              # probe box height
CLEAR_Z = (30, 40, 60, 100, 150)
CLEAR_EXCL_M = 30.0
OSDAR_FIT = {'1', '3', '7', '9', '15', '20'}            # dev sequences; 13,14,16,18,19 held out
RIDE_STEP = 4                # every 4th ride frame (in-sample only)
RG_STEP = 6                  # ceil(n/6) evenly spaced frames per RailGoerl24 scenario
SYN_SCENES = ('scenC', 'scenD', 'scenE', 'scenF', 'scenG')
SYN_STEP = 15
RIDE_VH, RIDE_FH, RIDE_F = 355.3, 10994.0, 4655.0
CAP_PERSON_BIN, CAP_OBJ, CAP_CLEAR, CAP_STRUCT, CAP_RIDE = 30, 60, 120, 60, 12
BINS = [(14, 30), (30, 60), (60, 120), (120, 1e9)]
GROUP_OSDAR = {'person': 'person', 'road_vehicle': 'vehicle', 'bicycle': 'vehicle', 'animal': 'animal',
               'buffer_stop': 'object', 'drag_shoe': 'object', 'flame': 'object', 'train': 'train',
               'catenary_pole': 'structure', 'signal_pole': 'structure', 'signal': 'structure', 'switch': 'structure'}
HAZARD_GROUPS = {'person', 'vehicle', 'animal', 'object', 'train'}


def okey(s):
    return hashlib.sha1(s.encode('utf-8')).hexdigest()


def rg_split(scen):
    if scen.startswith('NSZ10_'):
        return 'fit'
    return 'fit' if int(hashlib.md5(scen.encode('utf-8')).hexdigest(), 16) % 2 == 0 else 'test'


def even(lst, k):
    if len(lst) <= k:
        return list(lst)
    return [lst[i] for i in np.round(np.linspace(0, len(lst) - 1, k)).astype(int)]


def band(rail):
    """copy of eval/external/railgoerl_e2e.py::band (ego band followed up from the bottom row)."""
    m = rail >= 128
    out = {}
    prev = W / 2.0
    for v in range(H - 1, int(H * 0.2), -1):
        row = m[v]
        if not row.any():
            continue
        d = np.diff(np.r_[0, row.astype(np.int8), 0])
        s, e = np.where(d == 1)[0], np.where(d == -1)[0]
        c = (s + e) / 2.0
        k = int(np.argmin(np.abs(c - prev)))
        if abs(c[k] - prev) > max(40, 0.5 * (e[k] - s[k])) and out:
            break
        out[v] = (float(c[k]), float(e[k] - s[k]))
        prev = c[k]
    return out


def inter(a, b):
    return not (a[2] <= b[0] or b[2] <= a[0] or a[3] <= b[1] or b[3] <= a[1])


def corr_at(corr, v):
    """corridor row nearest to v (rows are stored every row); None outside."""
    if not corr:
        return None
    vs = np.array([c[0] for c in corr])
    i = int(np.argmin(np.abs(vs - v)))
    return corr[i] if abs(vs[i] - v) <= 1.5 else None


def window(corr, v, Z, f):
    c = corr_at(corr, v)
    if c is None:
        return None
    _, u, hw, _ = c
    h = PROBE_H_M * f / Z
    return [round(u - hw, 1), round(v - h, 1), round(u + hw, 1), round(v, 1)]


def window_extrap(corr, v, Z, f):
    """ride only (pilot rule): corridor centre linearly extrapolated from the top 30 corridor rows when the band ends
    below the probe row."""
    w = window(corr, v, Z, f)
    if w is not None or len(corr) < 10:
        return w
    top = corr[:30]
    p = np.polyfit([c[0] for c in top], [c[1] for c in top], 1)
    u = float(np.polyval(p, v))
    hw = CORR_HALF_M * f / Z
    return [round(u - hw, 1), round(v - PROBE_H_M * f / Z, 1), round(u + hw, 1), round(v, 1)]


def crop_for(box):
    """VLM view: square, tight around the boxed candidate (side 1.3 x the longer box side, at least 64 px; the
    processor upsamples). Pilot lesson: a wide crop made the VLM answer about the whole view, not the box."""
    x0, y0, x1, y1 = box
    S = int(np.clip(round(1.3 * max(x1 - x0, y1 - y0)), 64, 720))
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    cx0 = int(np.clip(round(cx - S / 2), 0, W - S))
    cy0 = int(np.clip(round(cy - S / 2), 0, H - S))
    return [cx0, cy0, cx0 + S, cy0 + S]


# ------------------------------------------------------------------ RailGoerl24
def railgoerl(images, gt, probes_src):
    base = os.path.join(ROOT, 'eval', 'external', 'railgoerl24')
    truth = sorted(json.load(open(os.path.join(base, 'truth.json'), encoding='utf-8')), key=lambda t: t['stem'])
    e2e = json.load(open(os.path.join(base, 'e2e.json'), encoding='utf-8'))
    f, geo = e2e['f'], e2e['geo']
    by_scen = {}
    for t in truth:
        by_scen.setdefault(t['scenario'], []).append(t)
    for scen in sorted(by_scen):
        lst = by_scen[scen]
        # every frame of the obstacle scenarios (otherwise the test obstacle set has n < 30)
        pick = lst if scen.startswith('Gegenstaende auf Gleis') else even(lst, math.ceil(len(lst) / RG_STEP))
        split = rg_split(scen)
        g = geo.get(scen)
        for t in pick:
            iid = 'rg_' + t['stem']
            images.append(dict(id=iid, src=f'eval/external/railgoerl24/frames/{t["stem"]}.jpg', dataset='railgoerl24',
                               split=split, scenario=scen, f_px=f, seg=f'eval/external/railgoerl24/seg/labels/{t["stem"]}.png'))
            corr, objs = [], []
            if g is not None:
                rail = cv2.imread(os.path.join(base, 'seg', 'rail', t['stem'] + '.png'), cv2.IMREAD_UNCHANGED)
                b = band(rail) if rail is not None else {}
                hh = g['h'] + 0.09
                for v in sorted(b):
                    dv = v - g['v_h']
                    if dv < 3:
                        continue
                    Z = f * hh / dv
                    corr.append([v, round(b[v][0], 1), round(CORR_HALF_M * f / Z, 1), round(Z, 2)])
            for k, x in enumerate(t['boxes']):
                x0, y0, x1, y1 = x['box']
                vf = min(H - 1, y1)
                Z = lat = None
                if g is not None and vf - g['v_h'] >= 3:
                    Z = f * (g['h'] + 0.09) / (vf - g['v_h'])
                    c = corr_at(corr, vf)
                    if c is not None:
                        lat = ((x0 + x1) / 2.0 - c[1]) * Z / f
                grp = 'person' if x['cls'] == 'person' else 'object'
                objs.append(dict(k=k, group=grp, cls=x['cls'], box=[round(q, 1) for q in x['box']],
                                 h_px=round(y1 - y0, 1), truncated=bool(x['truncated']),
                                 Z=None if Z is None else round(Z, 2), lat=None if lat is None else round(lat, 2)))
            gt[iid] = dict(dataset='railgoerl24', split=split, f_px=f, corridor=corr, objects=objs,
                           excuse=[o['box'] for o in objs])
            probes_src.append(iid)


# ------------------------------------------------------------------ OSDaR23
def osdar(images, gt, probes_src):
    base = os.path.join(ROOT, 'eval', 'external', 'osdar23')
    for s in sorted(os.listdir(base)):
        tp = os.path.join(base, s, 'truth.json')
        if not os.path.exists(tp):
            continue
        d = json.load(open(tp, encoding='utf-8'))
        split = 'fit' if s.split('_')[0] in OSDAR_FIT else 'test'
        T, K, f = np.array(d['T_cam']), np.array(d['K_out']), d['f_px']
        for fr in d['frames']:
            stem = os.path.splitext(fr['frame'])[0]
            iid = f'os_{s.split("_")[0]}_{stem}'
            images.append(dict(id=iid, src=f'eval/external/osdar23/{s}/frames/{fr["frame"]}', dataset='osdar23',
                               split=split, scenario=s, f_px=f, seg=f'eval/external/osdar23/{s}/seg/labels/{stem}.png'))
            corr = []
            c = np.array(fr['ego_centre'] or [], float).reshape(-1, 2)
            reach = fr['ego_reach_m'] or 0.0
            if len(c) >= 2 and reach > 10:
                rows = {}
                for X in np.arange(max(8.0, c[0, 0]), min(reach, c[-1, 0]), 0.25):
                    Y = float(np.interp(X, c[:, 0], c[:, 1]))
                    uv, dep = G.project(T, K, np.array([[X, Y, 0.0], [X, Y + CORR_HALF_M, 0.0], [X, Y - CORR_HALF_M, 0.0]]))
                    v = int(round(uv[0, 1]))
                    if 0 <= v < H and v not in rows and dep[0] > 0:
                        rows[v] = [v, round(float(uv[0, 0]), 1), round(abs(float(uv[2, 0] - uv[1, 0])) / 2, 1), round(float(X), 2)]
                corr = [rows[v] for v in sorted(rows)]
            o3 = {o['id']: o for o in fr['objects']}
            objs, excuse = [], []
            if 'boxes2d' in fr:
                for k, b in enumerate(fr['boxes2d']):
                    grp = GROUP_OSDAR.get(b['type'])
                    if grp is None:
                        continue
                    m = o3.get(b['id'])
                    Z = m['X'] if m else None
                    lat = (m['lat_track'] if m['lat_track'] is not None else None) if m else None
                    x0, y0, x1, y1 = b['box']
                    objs.append(dict(k=k, group=grp, cls=b['type'], box=[round(q, 1) for q in b['box']], h_px=round(y1 - y0, 1),
                                     truncated=bool(b['clipped']), Z=Z, lat=None if lat is None else round(lat, 2), src='2d'))
            else:
                for k, o in enumerate(fr['objects']):
                    grp = GROUP_OSDAR.get(o['type'])
                    if grp is None or not o['in_crop']:
                        continue
                    x0, y0, x1, y1 = o['bbox']
                    objs.append(dict(k=k, group=grp, cls=o['type'], box=[round(q, 1) for q in o['bbox']], h_px=round(y1 - y0, 1),
                                     truncated=bool(x0 < 0 or y0 < 0 or x1 > W or y1 > H), Z=o['X'],
                                     lat=None if o['lat_track'] is None else round(o['lat_track'], 2), src='3d'))
            for o in fr['objects']:                       # every in-crop 3D hazard (trains included) excuses a detection
                if o['in_crop'] and GROUP_OSDAR.get(o['type']) in HAZARD_GROUPS:
                    excuse.append([round(q, 1) for q in o['bbox']])
            excuse += [o['box'] for o in objs if o['group'] in HAZARD_GROUPS]
            struct = []
            for o in fr['objects']:
                if GROUP_OSDAR.get(o['type']) != 'structure' or not o['in_crop']:
                    continue
                lat = o['lat_track'] if o['lat_track'] is not None else o['lat_y']
                x0, y0, x1, y1 = [float(q) for q in o['bbox']]
                bx = [max(0.0, x0), max(0.0, y0), min(W - 1.0, x1), min(H - 1.0, y1)]
                if lat is not None and abs(lat) <= 6.0 and bx[3] - bx[1] >= 10 and bx[2] > bx[0]:
                    struct.append(dict(id=o['id'], cls=o['type'], box=[round(q, 1) for q in bx], Z=o['X'], lat=round(lat, 2)))
            def near(o):
                lt = o['lat_track'] if o['lat_track'] is not None else o.get('lat_y')
                return lt is not None and abs(lt) <= 6.0
            hz3 = [o['X'] for o in fr['objects'] if o['in_crop'] and GROUP_OSDAR.get(o['type']) in HAZARD_GROUPS and near(o)]
            gt[iid] = dict(dataset='osdar23', split=split, f_px=f, corridor=corr, objects=objs, excuse=excuse,
                           structures=struct, hazard_Z=hz3)
            probes_src.append(iid)


# ------------------------------------------------------------------ ride (in-sample) and synthetic (robustness)
def ride(images, gt):
    from build_data import load_ins
    ins, *_ = load_ins()
    ti, odo = np.array(ins['t'], float), np.array(ins['odo'])
    frames = list(csv.DictReader(open(os.path.join(ROOT, 'frames.csv'), encoding='utf-8')))
    objs = json.load(open(os.path.join(ROOT, 'eval', 'labels', 'objects.json'), encoding='utf-8'))['objects']
    S = {o['name']: o['s_label_m'] for o in objs}
    out = []
    for i, fr in enumerate(frames):
        if i % RIDE_STEP:
            continue
        stem = os.path.splitext(os.path.basename(fr['file']))[0]
        iid = 'ride_' + stem
        images.append(dict(id=iid, src=fr['file'], dataset='ride', split='insample', scenario='ride', f_px=RIDE_F,
                           seg=f'tools/rails/seg_m2f/labels/{stem}.png', frame=i))
        rail = cv2.imread(os.path.join(ROOT, 'tools', 'rails', 'seg_m2f', 'rail', stem + '.png'), cv2.IMREAD_UNCHANGED)
        b = band(rail) if rail is not None else {}
        corr = []
        for v in sorted(b):
            if v - RIDE_VH < 3:
                continue
            Z = RIDE_FH / (v - RIDE_VH)
            corr.append([v, round(b[v][0], 1), round(CORR_HALF_M * RIDE_F / Z, 1), round(Z, 2)])
        o_now = float(np.interp(int(fr['time_ms']) - 175, ti, odo))
        Zs = {n: round(s - o_now, 2) for n, s in S.items()}
        gt[iid] = dict(dataset='ride', split='insample', f_px=RIDE_F, corridor=corr, objects=[], excuse=[], ride_Z=Zs, frame=i)
        out.append(iid)
    return out


def synthetic(images):
    for sc in SYN_SCENES:
        d = os.path.join(ROOT, 'eval', 'synth', sc, 'frames')
        for j, fn in enumerate(sorted(os.listdir(d))):
            if j % SYN_STEP == 0:
                images.append(dict(id=f'syn_{sc}_{os.path.splitext(fn)[0]}', src=f'eval/synth/{sc}/frames/{fn}',
                                   dataset='synthetic', split='robust', scenario=sc, f_px=RIDE_F, seg=None))


# ------------------------------------------------------------------ probes
def make_probes(gt, ext_ids, ride_ids):
    pr = []

    def add(kind, iid, box, Z, **kw):
        p = dict(id=f'{kind}:{iid}:{len(pr)}', kind=kind, image=iid, dataset=gt[iid]['dataset'], split=gt[iid]['split'],
                 box=box, Z=round(Z, 2), crop=crop_for(box))
        p.update(kw)
        pr.append(p)

    for ds in ('railgoerl24', 'osdar23'):
        for split in ('fit', 'test'):
            ids = [i for i in ext_ids if gt[i]['dataset'] == ds and gt[i]['split'] == split]
            f = None
            pers, objs, clear, struct = [], [], [], []
            for iid in ids:
                g = gt[iid]
                f = g['f_px']
                for o in g['objects']:
                    if o['truncated'] or o['Z'] is None or o['lat'] is None or abs(o['lat']) > CORR_HALF_M:
                        continue
                    vf = min(H - 1, o['box'][3])
                    wnd = window(g['corridor'], vf, o['Z'], f)
                    if wnd is None:
                        continue
                    rec = (iid, o, wnd)
                    if o['group'] == 'person' and o['h_px'] >= 14:
                        pers.append(rec)
                    elif o['group'] in ('object', 'vehicle', 'animal'):
                        objs.append(rec)
                hzZ = [o['Z'] for o in g['objects'] if o['group'] in HAZARD_GROUPS and o['Z'] is not None] + g.get('hazard_Z', [])
                allb = [o['box'] for o in g['objects'] if o['group'] in HAZARD_GROUPS] + g['excuse']
                for Z in CLEAR_Z:
                    if not g['corridor']:
                        break
                    zs = np.array([c[3] for c in g['corridor']])
                    j = int(np.argmin(np.abs(zs - Z)))
                    if abs(zs[j] - Z) > 0.08 * Z:
                        continue
                    v = g['corridor'][j][0]
                    wnd = window(g['corridor'], v, Z, f)
                    if wnd is None or wnd[1] < 0 or not (0 <= (wnd[0] + wnd[2]) / 2 < W):
                        continue
                    wnd = [max(0.0, wnd[0]), wnd[1], min(W - 1.0, wnd[2]), wnd[3]]
                    if any(inter(wnd, b) for b in allb) or any(abs(z - Z) <= CLEAR_EXCL_M for z in hzZ):
                        continue
                    clear.append((iid, Z, wnd))
                for s in g.get('structures', []):
                    struct.append((iid, s))
            for lo, hi in BINS:
                for iid, o, wnd in even([r for r in pers if lo <= r[1]['h_px'] < hi], CAP_PERSON_BIN):
                    add('hazard', iid, wnd, o['Z'], group='person', obj_px_h=o['h_px'], obj_k=o['k'], gt_box=o['box'])
            for iid, o, wnd in even(objs, CAP_OBJ):
                add('hazard', iid, wnd, o['Z'], group=o['group'], obj_px_h=o['h_px'], obj_k=o['k'], gt_box=o['box'])
            for iid, Z, wnd in even(clear, CAP_CLEAR):
                add('clear', iid, wnd, Z, group=None)
            for iid, s in even(struct, CAP_STRUCT):
                add('structure', iid, s['box'], s['Z'], group=s['cls'], gt_box=s['box'])
    # ride, in-sample (hindsight labels), same probe geometry
    hm = {'person_near': 1.7, 'person_far': 1.7, 'tripod': 1.5}
    for name in ('person_near', 'person_far', 'tripod'):
        cand = [i for i in ride_ids if 35 <= gt[i]['ride_Z'][name] <= 450]
        for iid in even(cand, CAP_RIDE):
            Z = gt[iid]['ride_Z'][name]
            wnd = window_extrap(gt[iid]['corridor'], RIDE_VH + RIDE_FH / Z, Z, RIDE_F)
            if wnd is None:
                continue
            others = [n for n in hm if n != name and 0.8 * Z <= gt[iid]['ride_Z'][n] <= min(700, Z * 8)]
            add('ride_hazard', iid, wnd, Z, group=name, obj_px_h=round(RIDE_F * hm[name] / Z, 1), contaminated=others)
    cand = [i for i in ride_ids if all(abs(z) > 700 for z in gt[i]['ride_Z'].values())]
    for k, iid in enumerate(even(cand, CAP_RIDE)):
        Z = [50, 100, 200, 400][k % 4]
        wnd = window_extrap(gt[iid]['corridor'], RIDE_VH + RIDE_FH / Z, Z, RIDE_F)
        if wnd is not None:
            add('ride_clear', iid, wnd, Z, group=None)
    return pr


def main():
    os.makedirs(OUT, exist_ok=True)
    images, gt, ext = [], {}, []
    osdar(images, gt, ext)
    railgoerl(images, gt, ext)
    ride_ids = ride(images, gt)
    synthetic(images)
    # audit TA5: images that carried a CPU-pilot probe (runs/q_vision_pilot/probes.json, results already seen) are
    # flagged; score.py drops them from the primary held-out tables and reports them separately.
    pilot = os.path.join(ROOT, 'runs', 'q_vision_pilot', 'probes.json')
    pp = json.load(open(pilot, encoding='utf-8')) if os.path.exists(pilot) else []
    seen = {p['image'] for p in pp}
    seen_sc = {p['scenario'] for p in pp if p.get('scenario')} | {p['id'].split(':')[1] for p in pp if p['set'].startswith('O-')}
    for im in images:
        im['pilot_seen'] = im['src'] in seen
        im['pilot_scene'] = im['scenario'] in seen_sc          # audit UA4: the pilot saw a frame of this scenario
        if im['id'] in gt:
            gt[im['id']]['pilot_seen'] = im['pilot_seen']
            gt[im['id']]['pilot_scene'] = im['pilot_scene']
    print('pilot-scene images', Counter((r['dataset'], r['split']) for r in images if r['pilot_scene']))
    print('pilot-seen images', Counter((r['dataset'], r['split']) for r in images if r['pilot_seen']))
    prio = {'fit': 0, 'test': 0, 'insample': 1, 'robust': 2}
    for im in images:
        im['order'] = f'{prio[im["split"]]}_{okey(im["id"])}'
        im['file'] = 'img/' + im['id'] + '.jpg'
    images.sort(key=lambda r: r['order'])
    probes = make_probes(gt, ext, ride_ids)
    for p in probes:
        p['order'] = ('0_' if p['split'] in ('fit', 'test') else '1_') + okey(p['id'])
        p['file'] = 'img/' + p['image'] + '.jpg'
    probes.sort(key=lambda r: r['order'])
    dump = lambda o, n: json.dump(o, open(os.path.join(OUT, n), 'w', encoding='utf-8'), indent=0, sort_keys=True)
    dump(images, 'images.json')
    dump(probes, 'probes.json')
    dump(gt, 'gt.json')
    print('images', Counter((r['dataset'], r['split']) for r in images))
    print('probes', Counter((p['dataset'], p['split'], p['kind']) for p in probes))
    nper = Counter()
    for iid, g in gt.items():
        for o in g['objects']:
            if o['group'] == 'person' and not o['truncated']:
                b = next((f'{lo}-{hi}' for lo, hi in [(0, 14)] + BINS if lo <= o['h_px'] < hi), '?')
                nper[(g['dataset'], g['split'], b)] += 1
    for k in sorted(nper):
        print('persons', k, nper[k])


if __name__ == '__main__':
    main()
