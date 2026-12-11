"""Part B measurement: blobs of v26 and v25 on every frame of a group -> eval/out/v26/partB/<tag>_<group>.json (scoring: v26b_score.py).
    python eval/v26b_run.py --group DEV --tag B0 [--set NAME=VALUE ...] [--only scenes|rg|ride]"""
import argparse, copy
from multiprocessing import Pool
from v26b_common import *
import v26_geom3 as G3

KIND_H = {'beam': .15, 'branch': .6, 'block': .6, 'drum': .9, 'barrier': 1., 'tripod': 1.6, 'pole': 2., 'box': .5}
SC = {'DEV': ('scenC', 'scenD', 'scenH'), 'CHECK': ('scenG', 'scenI'), 'REPORT': ('scenA', 'scenB', 'scenE', 'scenF', 'scenJ')}


def strip(b):
    return {k: (round(v, 3) if isinstance(v, float) else v) for k, v in b.items() if k != 'reg'}


def v25_blobs(labels, rail, v_h):
    v = C.FrameView(labels, rail, v_h); out = []
    for c in v._components():
        r = c['h'] / (P.F_PX * P.PERSON_H_M / c['Z'])
        if 0.25 <= r <= 2.0:
            uc, _ = v.centre_at(c['v'])
            out.append(dict(kind='person' if c['person_frac'] >= .5 else 'thing', r1=int(c['v']), z_foot=round(float(c['Z']), 1), x0=round(float(c['u'] - c['w'] / 2), 1), x1=round(float(c['u'] + c['w'] / 2), 1), ratio=round(float(r), 2), lat=round(float(c['lat']), 2)))
    return out


def px(b, ax):
    """image columns of the blob's lower quarter"""
    r = sorted(b['reg'])[-max(2, len(b['reg']) // 4):]; k = P.F_PX / ax.Z
    return float(min(ax.u[q] + (B.LAT[b['reg'][q][0]] - .025) * k[q] for q in r)), float(max(ax.u[q] + (B.LAT[b['reg'][q][1]] + .025) * k[q] for q in r))


def one(rail, lab, ax, bl, info, v_h, **kw):
    bb = []
    for b in bl:
        d = strip(b); d['x0'], d['x1'] = [round(v, 1) for v in px(b, ax)]; bb.append(d)
    return dict(v_h=v_h, blobs=bb, v25=v25_blobs(lab, rail, v_h), z_judge=ax.z_judge, reach=info['reach'], hole=kw.pop('hole', None), **kw)


LINES = (.01, .02, .03, .05, .07, .1, .15, .2, .3, .5)


def strip_det(dm, rail, ax, odo=None):
    """strip detections for every line of the grid: {line: [(distance, row)]}"""
    z, d = dm.update(rail, ax, odo)
    return {str(l): [(round(x, 1), int(round(ax.v_h + P.F_FOOT / x))) for x in dm.edges(z, d, l)] for l in LINES}


def single(rail, lab, anchor, k):
    tm = B.TrackMap(anchor, k); ax = B.fit(rail >= 128, tm, 0.0)
    bl, info = B.missing_blobs(rail, ax, None, lab, THING); return ax, bl, info


def hole_stats(rail, ax, v, h_m, lat0, lat1, thr=(0.5, 0.8, 0.9)):
    """lowest rail probability on the object (its rows, its width inside the band) and whether a hole exists at each threshold"""
    q = B.rectify(rail, ax); Z = P.F_FOOT / max(1.0, v - ax.v_h); t = int(max(0, v - h_m * P.F_PX / Z)); c = (B.LAT >= lat0) & (B.LAT <= lat1)
    s = q[t:int(min(v, ax.H - 1)) + 1][:, c]
    if np.isfinite(s).sum() < 4:
        return None
    return dict(mean=round(float(np.nanmean(s)), 3), **{f'lt{int(100 * x)}': round(float(np.mean(s[np.isfinite(s)] < x)), 3) for x in thr})


def do_scene(a):
    sc, flags = a
    setflags(flags); pk = Package(f'{PK}/synth/{sc}'); obs = json.load(open(pk.path + '/truth.json'))['objects']; out = []
    odo = [pk.odo(i) for i in range(len(pk.fr))]
    for r in pk.run(60, len(pk.fr) - 1, warm=40, strip=strip_det):
        o_ = []
        for o in obs:
            z = o['s'] - r['odo']
            if 10 < z < 400:
                kind = o.get('kind', 'person'); h = KIND_H.get(kind, 1.75) * o.get('scale', 1.0); w = {'beam': 3.0, 'branch': 2.5, 'block': .96, 'barrier': 1.3, 'drum': .6, 'box': .6, 'pole': .08, 'tripod': 1.0}.get(kind, .5) * o.get('scale', 1.0)
                v = r['v_h'] + P.F_FOOT / z
                o_.append(dict(name=o['name'], kind=kind, z=round(z, 1), v=round(v, 1), lat=o['lat'], w=w, hole=hole_stats(r['rail'], r['ax'], v, h, o['lat'] - w / 2, o['lat'] + w / 2) if z < 200 else None))
        out.append(one(r['rail'], r['labels'], r['ax'], r['blobs'], r['info'], r['v_h'], src=sc, i=r['i'], odo=r['odo'], objs=o_, tracks=r['tracks'], strip=r['strip']))
    return out


def do_ride(a):
    group, flags = a
    setflags(flags); pk = Package(PK + '/ride'); base = 101 if group == 'DEV' else 104; out = []
    rng = np.random.default_rng(301 if group == 'DEV' else 303)
    for k in range(20):
        i = base + 12 * k; z3, side = float(rng.uniform(20, 100)), int(rng.choice([-1, 1]))
        for blade in (False, True):
            tm = B.TrackMap(ANCHOR); dm = B.DoubtMap()
            for j in range(i - 34, i + 1):
                rail, lab, vh, o = pk.rail(j), pk.labels(j), pk.v_h(j), pk.odo(j)
                if blade:
                    m = G3.damage_at('P3', dict(z3=z3, side=side), rail >= 128, pk.odo(i) - o); lab = np.where(m & (rail < 128), 12, lab).astype(np.uint8); rail = np.where(m & (rail < 128), 255, rail).astype(np.uint8)
                ax = B.fit(rail >= 128, tm, o, v_h=vh, k_ins=pk.k_ins(j)); bl, info = B.missing_blobs(rail, ax, tm, lab, THING); sd = strip_det(dm, rail, ax, o)
            out.append(one(rail, lab, ax, bl, info, vh, src='ride_blade' if blade else 'ride_clear', i=i, objs=[], label='T' if blade else 'S', strip=sd))
    return out


def do_stretch(a):
    """clear ride 60-340, every frame, for steady false blobs"""
    _, flags = a
    setflags(flags); pk = Package(PK + '/ride')
    return [dict(one(r['rail'], r['labels'], r['ax'], r['blobs'], r['info'], r['v_h'], src='ride_stretch', i=r['i'], odo=r['odo'], objs=[], strip=r['strip']), tracks=r['tracks']) for r in pk.run(60, 340, warm=30, strip=strip_det)]


def do_rg(a):
    group, flags = a
    setflags(flags); out = []
    truth = {e['stem']: e for e in json.load(open(MAIN + '/eval/external/railgoerl24/truth.json'))}
    ob = json.load(open(PKG + '/eval/labels/v26_rg_objects.json')); sets = json.load(open(PKG + '/eval/labels/v26_partB_sets.json'))
    load = lambda st: (gray(f'{RGS}/rail/{st}.png'), gray(f'{RGS}/labels/{st}.png'))
    f = json.load(open(PKG + '/eval/out/cue_refit_geometry.json'))['f_px']

    def fam(rec):
        g = ob['geometry'][ob['family'][str(rec)]]
        set_geom(F_PX=f, F_TIMES_H=f * g['h'], F_FOOT=f * (g['h'] + .09), CAM_H=g['h'], V_H=g['v_h'], U_VP=g['u_vp'], BW_SLOPE=P.RAIL_BAND_W / g['h'])
        return (g['x0'], g['th']), g['k']

    def add(st, anchor, k, boxes, other, src, kind=None, y_min=0, label=None):
        rail, lab = load(st); ax, bl, info = single(rail, lab, anchor, k); objs = []
        for b in boxes:
            z = P.F_FOOT / max(1.0, b[3] - P.V_H); u = np.interp(z, B._zg, ax.path); lat = [(x - P.U_VP) * z / P.F_PX - u for x in (b[0], b[2])]
            objs.append(dict(name=f'{src}:{kind}', kind=kind, z=round(z, 1), z_eq=round(z * GEO0['F_PX'] / P.F_PX, 1), v=b[3], box=b, lat=round(float(np.mean(lat)), 2), w=round(float(lat[1] - lat[0]), 2), hole=hole_stats(rail, ax, b[3], (b[3] - b[1]) * z / P.F_PX, *lat)))
        out.append(one(rail, lab, ax, bl, info, float(P.V_H), src=src, stem=st, objs=objs, other=other, y_min=y_min, label=label, strip=strip_det(B.DoubtMap(), rail, ax)))

    for e in ob['objects']:
        if e['set'] != group:
            continue
        an, k = fam(e['rec'])
        for fr in (e['f'] if isinstance(e['f'], list) else [e['f']]):
            st = f"{e['rec']:02d}_{fr:08d}"; tb = [b['box'] for b in truth[st]['boxes']]
            main = tb[:1] if e['boxes'] == 'truth' else e['boxes']; oth = tb if (e.get('other') == 'truth' or e['boxes'] == 'truth') else e.get('other', []) + tb
            add(st, an, k, main, oth, f"rec{e['rec']}", e['kind'])
    for e in ob['clear']:
        if e['set'] == group:
            an, k = fam(e['rec'])
            for fr in e['f']:
                st = f"{e['rec']:02d}_{fr:08d}"; add(st, an, k, [], [b['box'] for b in truth[st]['boxes']], 'rg_switch', y_min=e['y_min'], label='T')
    for part in ('persons', 'clear'):
        for e in sets[part]:
            if e['set'] != group:
                continue
            rg_geom(e['scenario']); a_ = sets['anchor'][e['scenario']]; tb = [b['box'] for b in truth[e['stem']]['boxes']]
            main = []
            if part == 'persons':
                for b in truth[e['stem']]['boxes']:
                    d = b['box'][3] - P.V_H
                    if b['cls'] == 'person' and d > 10:
                        z = P.F_FOOT / d; lt = ((b['box'][0] + b['box'][2]) / 2 - P.U_VP) * z / P.F_PX - a_['x0'] - a_['th'] * z
                        if 6 <= z <= 52 and abs(lt) <= .6:
                            main.append(b['box'])
            add(e['stem'], (a_['x0'], a_['th']), 0.0, main, tb, 'rg_person' if part == 'persons' else 'rg_clear', 'person', label=e.get('label'))
    if group == 'CHECK':
        osdar_geom(); lab_ = [e for e in json.load(open(PKG + '/eval/labels/turnout_HO.json'))['labels'] if e['label'] in 'TS' and e['scenario'][:2] in ('14', '18')]
        for s in sorted({e['scenario'] for e in lab_}):
            es = [e for e in lab_ if e['scenario'] == s]; dd = f'{OSD}/{s}/seg'
            rails = {e['stem']: gray(f"{dd}/rail/{e['stem']}.png") for e in es}
            an = G3.A.calibrate_anchor([r >= 128 for r in rails.values()], v_h=P.V_H)[:2]
            for e in es:
                rail, lab = rails[e['stem']], gray(f"{dd}/labels/{e['stem']}.png"); ax, bl, info = single(rail, lab, an, 0.0)
                out.append(one(rail, lab, ax, bl, info, float(P.V_H), src='osdar', stem=s[:2] + '_' + e['stem'], objs=[], other=[], y_min=0, label=e['label'], strip=strip_det(B.DoubtMap(), rail, ax)))
    set_geom()
    return out


def setflags(flags):
    for kv in flags:
        k, v = kv.split('='); assert hasattr(B, k), k; setattr(B, k, type(getattr(B, k))(float(v)) if not isinstance(getattr(B, k), bool) else v in ('1', 'True'))


def _go(j):
    return j[0](j[1])


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--group', required=True); ap.add_argument('--tag', required=True); ap.add_argument('--set', nargs='*', default=[]); ap.add_argument('--only', default=''); ap.add_argument('--procs', type=int, default=4); a = ap.parse_args()
    jobs = []
    if a.only in ('', 'scenes'):
        jobs += [(do_scene, (s, a.set)) for s in SC[a.group]]
    if a.group != 'REPORT':
        if a.only in ('', 'rg'):
            jobs += [(do_rg, (a.group, a.set))]
        if a.only in ('', 'ride'):
            jobs += [(do_ride, (a.group, a.set))] + ([(do_stretch, (a.group, a.set))])
    with Pool(a.procs) as p:
        res = [x for r in p.imap(_go, jobs, chunksize=1) for x in r]
    d = PKG + '/eval/out/v26/partB'; os.makedirs(d, exist_ok=True)
    json.dump(res, open(f'{d}/{a.tag}_{a.group}.json', 'w')); print(a.tag, a.group, len(res), 'frames')
