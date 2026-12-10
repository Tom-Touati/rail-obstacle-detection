"""Blob study (pre-registration: eval/out/blob_study_prereg.md, frozen). Part A: clear-track blob rate per frame type
(T turnout / S mapped structure / C clear, C* truly clear) per dataset (ride, RailGoerl24, OSDaR23), with the decomposition
of blob hits by label class. The detector code (v16 camera.py) is unchanged; nothing here reads evaluate.py.

    python eval/blob_study.py collect <ride|rg|osdar> [--out eval/out/blob_study]   # per-frame features + H0 queries
    python eval/blob_study.py tableA                                               # Part A tables -> eval/out/blob_study_partA.md

Labelled hazards (eval/labels/objects.json, hazard true) are used only to skip H0 queries within 30 m of them and as the
"other objects" of the joint blob assignment, exactly as eval/fit_cue_llr.py did. No segment definition uses them.
"""
import argparse, csv, gzip, json, math, os, sys, zlib
import numpy as np

PKG = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
SOL = os.environ.get('BLOB_SOLUTION_DIR', os.path.join(PKG, 'solution_v16'))
sys.path.insert(0, SOL)
sys.path.insert(0, os.path.join(PKG, 'eval'))
import params as P  # noqa: E402
from camera import FrameView, _bg_lut, PERSONS, VEHICLES, ANIMAL  # noqa: E402
import confidence as C  # noqa: E402
from perception import optimal_assignment  # noqa: E402
import fit_cue_llr_external as FX  # noqa: E402  (loaders and helpers of PR #186; imports solution_v16)

HP_LO, HP_HI, Q_PER = 8.0, 160.0, 40
OUT = os.path.join(PKG, 'eval', 'out', 'blob_study')
REAL = set(PERSONS) | set(VEHICLES) | {0, 1}
STRUCT = {32, 35, 37, 39, 44, 45, 46, 47, 48, 49, 50}
SMALL = {33, 34, 38, 40, 42, 51}


def class_group(cid):
    if cid in PERSONS:
        return 'person'
    if cid in STRUCT:
        return 'pole_sign_structure'
    if cid in VEHICLES:
        return 'vehicle'
    if cid in (0, 1):
        return 'animal'
    if cid in SMALL:
        return 'small_object'
    return 'other'


def tier_of_hp(hp):
    t = 0
    for k, e in enumerate(C.TIERS):
        if hp >= e:
            t = k
    return t


def rng_for(ds, key):
    return np.random.default_rng((zlib.crc32(f'{ds}:{key}'.encode()) ^ 22) & 0xffffffff)


def cues_and_blobs(v, Z, other_Z):
    """cues_as_runtime of eval/fit_cue_llr.py, also returning the blobs given to the query."""
    objs = [('q', Z)] + [(f'o{k}', z) for k, z in enumerate(other_Z) if z > 5]
    cands = {}
    for tid, z in objs:
        cs = v.candidates(z)
        for c in cs:
            c['cost'] = c['score'] + 2.0 * abs(math.log(max(c['ratio'], 1e-3)))
        cands[tid] = cs
    best = optimal_assignment([t for t, _ in objs], cands, P.UNMATCHED_COST)
    taken = set(c['k'] for c in best.values())
    mine = [best['q']] if 'q' in best else []
    for c in sorted(cands['q'], key=lambda c: c['cost']):
        if c['k'] not in taken and mine:
            taken.add(c['k']); mine.append(c)
    return v.cues(Z, mine), mine


def blob_class(view, c):
    """Dominant non-background label class inside the blob's bounding box (a blob is a connected non-background segment)."""
    x0 = int(max(0, c['u'] - c['w'] / 2)); x1 = int(min(view.labels.shape[1], c['u'] + c['w'] / 2 + 1))
    y0 = int(max(0, c['top'])); y1 = int(min(view.H, c['v'] + 1))
    sub = view.labels[y0:y1, x0:x1].ravel()
    sub = sub[~_bg_lut[sub]]
    if sub.size == 0:
        return 'other'
    return class_group(int(np.bincount(sub).argmax()))


def wide_frac(view):
    """Share of band rows in the 16-80 px person-height window with corridor width ratio >= 1.4; (frac, n rows)."""
    v = np.arange(view.H)
    dv = v - view.v_h
    with np.errstate(divide='ignore', invalid='ignore'):
        Z = np.where(dv > 0.5, P.F_FOOT / dv, np.inf)
    hp = P.F_PX * P.PERSON_H_M / Z
    sel = np.isfinite(view.centre) & (hp >= 16) & (hp <= 80)
    n = int(sel.sum())
    if n == 0:
        return float('nan'), 0
    exp_w = P.RAIL_BAND_W * dv / P.CAM_H
    wr = view.corridor_px / np.maximum(exp_w, 1.0)
    return float(np.mean(wr[sel] >= 1.4)), n


def recognisable_near(view):
    """True if a person / rider / animal / vehicle component stands within hp >= 8 px and 3 m lateral of the band centre."""
    import cv2
    m = np.isin(view.labels, list(REAL)).astype(np.uint8)
    n, cc, st, ce = cv2.connectedComponentsWithStats(m, 8)
    for k in range(1, n):
        x, y, w, h, a = st[k]
        vb = y + h - 1
        if h < 3 or vb <= view.v_h + 1:
            continue
        Z = view.range_of_row(vb)
        if P.F_PX * P.PERSON_H_M / Z < 8.0:
            continue
        uc, _ = view.centre_at(vb)
        if abs((x + w / 2.0 - uc) * Z / P.F_PX) <= 3.0:
            return True
    return False


def run_queries(ds, key, view, others, skip):
    """H0 queries of one frame; skip(Z) -> bool for the hazard exclusion. Returns compact records."""
    rng = rng_for(ds, key)
    out = []
    for _ in range(Q_PER):
        hp = math.exp(rng.uniform(math.log(HP_LO), math.log(HP_HI)))
        Z = P.F_PX * P.PERSON_H_M / hp
        if skip(Z):
            continue
        c, mine = cues_and_blobs(view, Z, others)
        if c is None:
            continue
        cls = ''
        if mine:
            best = max(mine, key=lambda b: (b['person_frac'] >= 0.5, b['ratio']))
            cls = blob_class(view, best)
        out.append([round(hp, 2), tier_of_hp(c['hp']), int(c['thing'] > 0), int(c['person'] > 0), cls])
    return out


def frame_record(i, t_s, view, queries, extra=None):
    wf, nrow = wide_frac(view)
    r = dict(i=i, t=t_s, wf=wf, nrow=nrow, R=int(recognisable_near(view)), reach=round(float(view.reach_m), 1), q=queries)
    if extra:
        r.update(extra)
    return r


# ------------------------------------------------------------------ datasets
def collect_ride():
    from tracking import Ego
    from osm_map import InfraMap
    ego = Ego()
    rows = list(csv.DictReader(open(os.path.join(PKG, 'ins.csv'))))
    lat, lon, tt = [], [], []
    for r in rows:
        s = {k: (float(v) if k not in ('time_ms', 'fix_quality') else v) for k, v in r.items()}
        s['time_ms'] = int(s['time_ms'])
        ego.add(s); tt.append(s['time_ms']); lat.append(s['lat_deg']); lon.append(s['lon_deg'])
    tt = np.array(tt, float); lat = np.array(lat); lon = np.array(lon)
    objs = json.load(open(os.path.join(PKG, 'eval', 'labels', 'objects.json')))['objects']
    haz = [o['s_label_m'] for o in objs if o['hazard']]
    allo = [o['s_label_m'] for o in objs]
    infra = InfraMap()
    from PIL import Image
    out = []
    for r in csv.DictReader(open(os.path.join(PKG, 'frames.csv'))):
        i, t = int(r['index']), int(r['time_ms'])
        stem = os.path.splitext(os.path.basename(r['file']))[0]
        lab = np.array(Image.open(os.path.join(PKG, 'tools', 'rails', 'seg_m2f', 'labels', stem + '.png')))
        rail = np.array(Image.open(os.path.join(PKG, 'tools', 'rails', 'seg_m2f', 'rail', stem + '.png')))
        t_exp = t - P.FRAME_LATENCY_MS
        odo = ego.odo_at(t_exp)
        pitch = ego.pitch_at(t_exp)
        v_h = P.V_H + P.PITCH_ROW_A + P.PITCH_ROW_B * pitch if pitch is not None else P.V_H
        view = FrameView(lab, rail, v_h)
        la, lo = float(np.interp(t_exp, tt, lat)), float(np.interp(t_exp, tt, lon))
        S = int(any(0.0 <= f['s'] - odo <= 450.0 for f in infra.ahead(la, lo, odo) if f['kind'] == 'bridge'))
        skip = lambda Z: any(abs(Z + odo - s) < 30 for s in haz)
        q = run_queries('ride', i, view, [s - odo for s in allo], skip)
        out.append(frame_record(i, t / 1000.0, view, q, dict(S=S, odo=round(odo, 2), ds='ride', grp='ride')))
        if i % 100 == 0:
            print('ride', i, flush=True)
    return out


def collect_rg():
    geo = json.load(open(os.path.join(PKG, 'eval', 'out', 'cue_refit_geometry.json'), encoding='utf-8'))
    f = geo['f_px']
    sc = {s: g for s, g in geo['scenarios'].items() if g['clean']}
    rg = FX.default_root('eval', 'external', 'railgoerl24')
    truth = [t for t in json.load(open(os.path.join(rg, 'truth.json'), encoding='utf-8')) if t['scenario'] in sc]
    out = []
    for n, t in enumerate(sorted(truth, key=lambda t: t['stem'])):
        lab, rail = FX.read_seg(os.path.join(rg, 'seg'), t['stem'])
        if lab is None:
            continue
        FX.set_geom(**FX.rg_geom(sc[t['scenario']], f))
        view = FrameView(lab, rail, v_h=P.V_H)
        objs = FX.rg_objects(view, t['boxes'], 1.0, 1.0)
        near = [o for o in objs if o['lat'] is None or abs(o['lat']) <= 2.5]
        skip = lambda Z: any(abs(math.log(o['Z'] / Z)) < 0.25 for o in near)
        q = run_queries('rg', t['stem'], view, [o['Z'] for o in near if o['lat'] is not None], skip)
        out.append(frame_record(n, float(t['stem'].split('_')[1]) / 30.0, view, q, dict(S=0, ds='rg', grp=t['scenario'], stem=t['stem'])))
        if n % 500 == 0:
            print('rg', n, flush=True)
    FX.set_geom()
    return out


STRUCT_SEQ = ('9_station', '13_station', '14_signals', '7_approach', '16_under_bridge', '18_vegetation_switch')


def collect_osdar():
    root = FX.default_root('eval', 'external', 'osdar23')
    out = []
    for seq in sorted(os.listdir(root)):
        d = os.path.join(root, seq)
        if not os.path.isfile(os.path.join(d, 'truth.json')):
            continue
        truth = json.load(open(os.path.join(d, 'truth.json'), encoding='utf-8'))
        FX.osdar_setup(truth)
        S = int(seq.startswith(STRUCT_SEQ))
        for n, fr in enumerate(truth['frames']):
            lab, rail = FX.read_seg(os.path.join(d, 'seg'), fr['frame'][:-4])
            if lab is None:
                continue
            view = FrameView(lab, rail)
            haz = FX.osdar_haz(fr)
            skip = lambda Z: any(abs(math.log(max(o['X'] - 0.07, 1.0) / Z)) < 0.25 for o in haz)
            q = run_queries('os', f'{seq}:{n}', view, [o['X'] - 0.07 for o in haz], skip)
            out.append(frame_record(n, 0.1 * n, view, q, dict(S=S, ds='osdar', grp=seq)))
    FX.set_geom()
    return out


def smooth_types(recs, half_s=0.5):
    """Frame type T / T? / S / C (C* = C and not R) per frame; wide_frac median over +-half_s within a group."""
    by = {}
    for r in recs:
        by.setdefault(r['grp'], []).append(r)
    for g, rs in by.items():
        rs.sort(key=lambda r: r['t'])
        t = np.array([r['t'] for r in rs]); wf = np.array([r['wf'] for r in rs]); nr = np.array([r['nrow'] for r in rs])
        for k, r in enumerate(rs):
            win = (np.abs(t - r['t']) <= half_s + 1e-6) if r['ds'] != 'rg' else (np.arange(len(rs)) == k)
            w = wf[win]; w = w[np.isfinite(w)]
            r['wf_med'] = float(np.median(w)) if len(w) else float('nan')
            r['unk'] = int(r['nrow'] < 40 or not len(w))
            if not r['unk'] and r['wf_med'] >= 0.25:
                r['type'] = 'T'
            elif r['S']:
                r['type'] = 'S'                       # a mapped structure needs no band (prereg order T > S; T? is only "not C")
            elif r['unk']:
                r['type'] = 'T?'
            else:
                r['type'] = 'C'
    return recs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['collect', 'tableA'])
    ap.add_argument('ds', nargs='?', choices=['ride', 'rg', 'osdar'])
    a = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    if a.cmd == 'collect':
        recs = dict(ride=collect_ride, rg=collect_rg, osdar=collect_osdar)[a.ds]()
        with gzip.open(os.path.join(OUT, f'frames_{a.ds}.json.gz'), 'wt', encoding='utf-8') as fh:
            json.dump(recs, fh)
        print(a.ds, len(recs), 'frames,', sum(len(r['q']) for r in recs), 'queries')
    else:
        import blob_study_tables as T
        T.main(OUT)


if __name__ == '__main__':
    main()
