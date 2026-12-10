"""Fit the camera cue likelihood-ratio table and kappa on EXTERNAL data only (pre-registration:
eval/out/cue_refit_prereg.md, frozen; amendments in its section 9). The ride is not read.

H1 (object on the track): RailGoerl24 annotated persons on the followed band (|lateral| <= 1.0 m) in the 39 clean
    scenarios, at native size and in n x n scale mosaics (n = 2, 3, 4), cue read at the foot-row range.
H0 (clear track): random query ranges (hp log-uniform 8-160 px) in the same RailGoerl24 frames / tiles and in the
    11 OSDaR23 sequences (ride pixel scale), skipping ranges near annotated hazards on or near the band.
Cues: solution_v16/camera.py FrameView unchanged, with each dataset's (and tile's) geometry set in params, read as at
    run time (joint one-to-one assignment with the other objects present; cues_as_runtime below is a verbatim copy of
    eval/fit_cue_llr.py's), binned by confidence.cue_cells and the unchanged TIERS.
Table: the v16 formula without the per-tier realism recalibration; shrinkage a, clip c and minimum count m chosen by
    grouped 5-fold cross-validated balanced log-loss over a fixed grid.
kappa: (1 - rho) / (1 + rho), rho = max of the 200 ms residual lag-1 correlations under H0 (OSDaR23 fixed places,
    10 Hz, lag 2 frames) and H1 (RailGoerl24 persons 15 video frames apart, converted with rho^(5/15)).

    python eval/fit_cue_llr_external.py --extra <dir with odd/ and mosaic/ from cue_refit_prep.py + segmentation>
        [--out solution_v21/cue_llr.json]
Writes the table and eval/out/cue_refit_fit.md (+ eval/out/cue_refit_samples.json.gz for the record).
"""
import argparse, gzip, hashlib, json, math, os, sys
import numpy as np
import cv2

PKG = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, os.path.join(PKG, 'solution_v16'))
import params as P  # noqa: E402
from camera import FrameView  # noqa: E402
import confidence as C  # noqa: E402
from perception import optimal_assignment  # noqa: E402

BLOBS, GAPS, WIDTHS = ('none', 'thing', 'person'), ('na', 'lo', 'mid', 'hi'), ('na', 'normal', 'wide', 'very_wide')
CELLS = [f'{b}|{g}' for b in BLOBS for g in GAPS]
TIERS = C.TIERS
GRID_A = [0.5, 2, 5, 10, 20, 50, 100, 200]
GRID_C = [1, 1.5, 2, 3, 4, 6]
GRID_M = [0, 3, 10, 30]
N_FOLDS = 5
HP_LO, HP_HI, Q_PER = 8.0, 160.0, 6
OSDAR_HAZ = {'person', 'crowd', 'road_vehicle', 'train', 'wagons', 'bicycle', 'group_of_bicycles', 'motorcycle', 'animal',
             'group_of_animals', 'wheelchair', 'drag_shoe', 'buffer_stop'}
BASE = {k: getattr(P, k) for k in ('F_PX', 'F_TIMES_H', 'F_FOOT', 'CAM_H', 'V_H', 'U_VP')}
rng = np.random.default_rng(21)


def default_root(*parts):
    p = os.path.join(PKG, *parts)
    return p if os.path.exists(p) else os.path.join(os.path.dirname(PKG), *parts)   # worktree inside the main checkout


def set_geom(**kw):
    for k, v in BASE.items():
        setattr(P, k, kw.get(k, v))


def cues_as_runtime(v, Z, other_Z):
    """Verbatim from eval/fit_cue_llr.py: blobs are assigned jointly to the query and the other objects present, and
    only the query's blobs count (M15)."""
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
    return v.cues(Z, mine)


def tier(hp):
    t = 0
    for k, e in enumerate(TIERS):
        if hp >= e:
            t = k
    return t


def sample(c, hyp, group, src, scale):
    b, g, w = C.cue_cells(c)
    return dict(h=hyp, t=tier(c['hp']), cell=f'{b}|{g}', w=w, g=group, src=src, s=scale, hp=round(c['hp'], 2))


def read_seg(seg, stem, rect=None):
    lab = cv2.imread(os.path.join(seg, 'labels', stem + '.png'), cv2.IMREAD_UNCHANGED)
    rail = cv2.imread(os.path.join(seg, 'rail', stem + '.png'), cv2.IMREAD_UNCHANGED)
    if lab is None or rail is None:
        return None, None
    if rect is not None:
        x0, y0, w, h = rect
        lab, rail = lab[y0:y0 + h, x0:x0 + w], rail[y0:y0 + h, x0:x0 + w]
    return np.ascontiguousarray(lab), np.ascontiguousarray(rail)


# ---------------------------------------------------------------- RailGoerl24
def rg_geom(g, f, sx=1.0, sy=1.0):
    return dict(F_PX=f * sy, F_TIMES_H=f * g['h'] * sy, F_FOOT=f * (g['h'] + 0.09) * sy, CAM_H=g['h'],
                V_H=g['v_h'] * sy, U_VP=g['u_vp'] * sx)


def rg_objects(view, boxes, sx, sy, pad=0):
    """Annotated boxes in tile coordinates with foot-row range and lateral offset from the band FrameView follows."""
    out = []
    for x in boxes:
        x0, y0, x1, y1 = x['box'][0] * sx, x['box'][1] * sy + pad, x['box'][2] * sx, x['box'][3] * sy + pad
        vf = min(view.H - 1, y1)
        dv = vf - view.v_h
        if dv < 2:
            continue
        Z = P.F_FOOT / dv
        vi = int(round(vf))
        lat = None
        if 0 <= vi < view.H and np.isfinite(view.centre[vi]):
            lat = ((x0 + x1) / 2.0 - view.centre[vi]) * Z / P.F_PX
        out.append(dict(cls=x['cls'], trunc=x['truncated'], Z=Z, lat=lat, box=(x0, y0, x1, y1)))
    return out


SKY = 27          # Mapillary Vistas 'Sky' (a BACKGROUND class of camera.py)
PAD = 48          # amendment A3: rows of sky added above a mosaic tile


def pad_tile(lab, rail, pad):
    """Amendment A3: camera.py blanks rows above int(V_H) - 40 (a fixed pixel count). In a 1/3 or 1/4 tile V_H is
    small, the index goes negative and wraps, blanking almost the whole tile. Sky rows on top shift the image without
    changing its geometry (V_H and the boxes move down by the same pad)."""
    lab = np.vstack([np.full((pad, lab.shape[1]), SKY, lab.dtype), lab])
    rail = np.vstack([np.zeros((pad, rail.shape[1]), rail.dtype), rail])
    return np.ascontiguousarray(lab), np.ascontiguousarray(rail)


def rg_frame(lab, rail, boxes, g, f, sx, sy, scen, scale, out, pad=0):
    geom = rg_geom(g, f, sx, sy)
    if pad:
        lab, rail = pad_tile(lab, rail, pad)
        geom['V_H'] += pad
    set_geom(**geom)
    view = FrameView(lab, rail, v_h=P.V_H)
    objs = rg_objects(view, boxes, sx, sy, pad)
    near = [o for o in objs if o['lat'] is None or abs(o['lat']) <= 2.5]
    for o in objs:                                          # H1: annotated persons on the band
        if o['cls'] != 'person' or o['trunc'] or o['lat'] is None or abs(o['lat']) > 1.0:
            continue
        c = cues_as_runtime(view, o['Z'], [q['Z'] for q in near if q is not o and q['lat'] is not None
                                           and q['cls'] == 'person'])   # A3: other persons (prereg section 3)
        if c is not None:
            out.append(sample(c, 1, 'rg:' + scen, 'rg', scale))
    for _ in range(Q_PER):                                  # H0: clear ranges
        hp = math.exp(rng.uniform(math.log(HP_LO), math.log(HP_HI)))
        Z = P.F_PX * P.PERSON_H_M / hp
        if any(abs(math.log(o['Z'] / Z)) < 0.25 for o in near):
            continue
        c = cues_as_runtime(view, Z, [q['Z'] for q in near if q['lat'] is not None])
        if c is not None:
            out.append(sample(c, 0, 'rg:' + scen, 'rg', scale))


def load_rg(rg_dir, extra, geo):
    f = geo['f_px']
    sc = {s: g for s, g in geo['scenarios'].items() if g['clean']}
    truth = {t['stem']: t for t in json.load(open(os.path.join(rg_dir, 'truth.json'), encoding='utf-8')) if t['scenario'] in sc}
    out = []
    for stem, t in sorted(truth.items()):                   # native stride-30 frames
        lab, rail = read_seg(os.path.join(rg_dir, 'seg'), stem)
        if lab is not None:
            rg_frame(lab, rail, t['boxes'], sc[t['scenario']], f, 1.0, 1.0, t['scenario'], 1, out)
    meta = json.load(open(os.path.join(extra, 'mosaic', 'meta.json'), encoding='utf-8'))
    for m in meta:                                          # scale mosaics
        for st, x0, y0, w, h in m['tiles']:
            lab, rail = read_seg(os.path.join(extra, 'mosaic', 'seg'), m['name'], (x0, y0, w, h))
            if lab is not None:
                rg_frame(lab, rail, truth[st]['boxes'], sc[m['scenario']], f, w / 1280, h / 720, m['scenario'], m['n'], out, PAD)
    return out


# ---------------------------------------------------------------- OSDaR23
def osdar_setup(truth):
    f, h = truth['f_px'], truth['cam_h_m']
    set_geom(F_PX=f, F_TIMES_H=f * h, F_FOOT=f * (h + 0.09), CAM_H=h)


def osdar_haz(fr):
    return [o for o in fr['objects'] if o['type'] in OSDAR_HAZ and (o['lat_track'] is None or abs(o['lat_track']) <= 2.5)]


def load_osdar(osdar_root, per_frame):
    out, seqs = [], []
    for seq in sorted(os.listdir(osdar_root)):
        d = os.path.join(osdar_root, seq)
        if not os.path.isfile(os.path.join(d, 'truth.json')):
            continue
        truth = json.load(open(os.path.join(d, 'truth.json'), encoding='utf-8'))
        osdar_setup(truth)
        views = []
        for fr in truth['frames']:
            lab, rail = read_seg(os.path.join(d, 'seg'), fr['frame'][:-4])
            if lab is None:
                views.append(None); continue
            view = FrameView(lab, rail)
            views.append(view)
            haz = osdar_haz(fr)
            others = [o['X'] - 0.07 for o in haz]
            for _ in range(per_frame):
                hp = math.exp(rng.uniform(math.log(HP_LO), math.log(HP_HI)))
                Z = P.F_PX * P.PERSON_H_M / hp
                if any(abs(math.log(max(o['X'] - 0.07, 1.0) / Z)) < 0.25 for o in haz):
                    continue
                c = cues_as_runtime(view, Z, others)
                if c is not None:
                    out.append(sample(c, 0, 'os:' + seq, 'os', 1))
        seqs.append((seq, truth, views))
    return out, seqs


# ---------------------------------------------------------------- table and cross-validation
def counts(S):
    """(tier, hyp) -> n, cell counts, width counts."""
    n = np.zeros((len(TIERS), 2)); kc = np.zeros((len(TIERS), 2, len(CELLS))); kw = np.zeros((len(TIERS), 2, len(WIDTHS)))
    ci = {c: i for i, c in enumerate(CELLS)}; wi = {w: i for i, w in enumerate(WIDTHS)}
    for s in S:
        n[s['t'], s['h']] += 1; kc[s['t'], s['h'], ci[s['cell']]] += 1; kw[s['t'], s['h'], wi[s['w']]] += 1
    return n, kc, kw


def table_from(n, kc, kw, a, c, m):
    joint, width = np.zeros(kc.shape[::2]), np.zeros(kw.shape[::2])

    def llr(k0, k1, n0, n1, q):
        if q <= 0:
            return 0.0
        p1 = (k1 + a * q) / (n1 + a); p0 = (k0 + a * q) / (n0 + a)
        return float(np.clip(math.log(p1 / p0), -c, c))
    for t in range(len(TIERS)):
        n0, n1 = n[t]
        for j in range(len(CELLS)):
            k0, k1 = kc[t, 0, j], kc[t, 1, j]
            q = (k0 + k1 + 0.5) / (n0 + n1 + 0.5 * len(CELLS))
            joint[t, j] = llr(k0, k1, n0, n1, q) if (k0 + k1) >= max(m, 1) else 0.0   # empty cell: 0 (A3 note: m = 0 acts as 1)
        for j, w in enumerate(WIDTHS):
            k0, k1 = kw[t, 0, j], kw[t, 1, j]
            q = (k0 + k1 + 0.5) / (n0 + n1 + 0.5 * len(WIDTHS))
            width[t, j] = 0.0 if (w == 'na' or k0 + k1 < max(m, 1)) else llr(k0, k1, n0, n1, q)
    return joint, width


def sample_llr(S, joint, width):
    ci = {c: i for i, c in enumerate(CELLS)}; wi = {w: i for i, w in enumerate(WIDTHS)}
    return np.array([joint[s['t'], ci[s['cell']]] + width[s['t'], wi[s['w']]] for s in S])


def fold_of(groups):
    order = sorted(groups, key=lambda g: hashlib.sha1(g.encode('utf-8')).hexdigest())
    return {g: k % N_FOLDS for k, g in enumerate(order)}


def balanced_loss(S, l):
    h = np.array([s['h'] for s in S]); t = np.array([s['t'] for s in S])
    per = []
    for k in range(len(TIERS)):
        i1, i0 = (t == k) & (h == 1), (t == k) & (h == 0)
        if i1.sum() >= 5 and i0.sum() >= 5:
            per.append(0.5 * np.mean(np.logaddexp(0, -l[i1])) + 0.5 * np.mean(np.logaddexp(0, l[i0])))
    return float(np.mean(per)) if per else float('nan')


def cross_validate(S):
    fo = fold_of(sorted({s['g'] for s in S}))
    folds = [([s for s in S if fo[s['g']] != k], [s for s in S if fo[s['g']] == k]) for k in range(N_FOLDS)]
    cnt = [counts(tr) for tr, _ in folds]
    res = []
    for a in GRID_A:
        for c in GRID_C:
            for m in GRID_M:
                ls = []
                for (tr, te), (n, kc, kw) in zip(folds, cnt):
                    j, w = table_from(n, kc, kw, a, c, m)
                    ls.append(balanced_loss(te, sample_llr(te, j, w)))
                ls = [x for x in ls if not math.isnan(x)]
                res.append(dict(a=a, c=c, m=m, loss=float(np.mean(ls)), sd=float(np.std(ls)), folds=len(ls)))
    best = min(r['loss'] for r in res)
    tied = [r for r in res if r['loss'] <= best + 0.001]
    pick = sorted(tied, key=lambda r: (-r['a'], r['c'], -r['m']))[0]
    return res, pick, fo


# ---------------------------------------------------------------- kappa
def frame_llr(c, joint, width):
    if c is None or c.get('occluded'):
        return None
    b, g, w = C.cue_cells(c)
    return joint[tier(c['hp']), CELLS.index(f'{b}|{g}')] + width[tier(c['hp']), WIDTHS.index(w)], tier(c['hp'])


def resid_rho(pairs):
    """pairs: list of ((llr, tier), (llr, tier)) of one hypothesis. Residual = llr - mean llr of its tier in these data."""
    if len(pairs) < 3:
        return float('nan'), float('nan'), len(pairs)
    by = {}
    for p in pairs:
        for l, t in p:
            by.setdefault(t, []).append(l)
    mu = {t: np.mean(v) for t, v in by.items()}
    x = np.array([p[0][0] - mu[p[0][1]] for p in pairs]); y = np.array([p[1][0] - mu[p[1][1]] for p in pairs])
    xr = np.array([p[0][0] for p in pairs]); yr = np.array([p[1][0] for p in pairs])
    cor = lambda a, b: float(np.corrcoef(a, b)[0, 1]) if a.std() > 0 and b.std() > 0 else float('nan')
    return cor(x, y), cor(xr, yr), len(pairs)


def iou(a, b):
    ix = max(0, min(a[2], b[2]) - max(a[0], b[0])); iy = max(0, min(a[3], b[3]) - max(a[1], b[1]))
    u = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - ix * iy
    return ix * iy / u if u > 0 else 0.0


def h1_pairs(rg_dir, extra, geo, joint, width, lag):
    """RailGoerl24 on-band persons in annotated frames `lag` video frames apart, matched by IoU (one-to-one)."""
    f = geo['f_px']
    sc = {s: g for s, g in geo['scenarios'].items() if g['clean']}
    fr = {}
    for t in json.load(open(os.path.join(rg_dir, 'truth.json'), encoding='utf-8')):
        if t['scenario'] in sc:
            fr[t['stem']] = (t, os.path.join(rg_dir, 'seg'))
    for t in json.load(open(os.path.join(extra, 'odd', 'truth.json'), encoding='utf-8')):
        fr[t['stem']] = (t, os.path.join(extra, 'odd', 'seg'))
    cache = {}

    def persons(stem):
        if stem in cache:
            return cache[stem]
        t, seg = fr[stem]
        lab, rail = read_seg(seg, stem)
        res = None
        if lab is not None:
            set_geom(**rg_geom(sc[t['scenario']], f))
            view = FrameView(lab, rail, v_h=P.V_H)
            objs = rg_objects(view, t['boxes'], 1.0, 1.0)
            near = [o for o in objs if o['lat'] is not None and abs(o['lat']) <= 2.5]
            res = []
            for o in objs:
                if o['cls'] != 'person' or o['trunc'] or o['lat'] is None or abs(o['lat']) > 1.0:
                    continue
                c = cues_as_runtime(view, o['Z'], [q['Z'] for q in near if q is not o])
                r = frame_llr(c, joint, width)
                if r is not None:
                    res.append((o['box'], r))
        cache[stem] = res
        return res
    pairs = []
    for stem in sorted(fr):
        pre, idx = stem[:2], int(stem[3:])
        nxt = f'{pre}_{idx + lag:08d}'
        if nxt not in fr:
            continue
        A, B = persons(stem), persons(nxt)
        if not A or not B:
            continue
        cand = sorted(((iou(a[0], b[0]), i, j) for i, a in enumerate(A) for j, b in enumerate(B)), reverse=True)
        ui, uj = set(), set()
        for v, i, j in cand:
            if v < 0.3:
                break
            if i in ui or j in uj:
                continue
            ui.add(i); uj.add(j)
            pairs.append((A[i][1], B[j][1]))
    return pairs


def h0_pairs_osdar(seqs, joint, width, places=40, lag=2):
    pairs = []
    for seq, truth, views in seqs:
        frs = truth['frames']
        if any(x.get('ins_speed') is None for x in frs):
            continue                                        # amendment A2: no INS speed in this prepared sequence
        osdar_setup(truth)
        ts = np.array([x['t'] for x in frs]); v = np.array([x['ins_speed'] or 0.0 for x in frs])
        odo = np.concatenate([[0.0], np.cumsum(0.5 * (v[1:] + v[:-1]) * np.diff(ts))])
        hp0 = np.exp(rng.uniform(math.log(HP_LO), math.log(HP_HI), places))
        for hp in hp0:
            Z0 = P.F_PX * P.PERSON_H_M / hp
            vals = {}
            for k, (x, view) in enumerate(zip(frs, views)):
                if view is None:
                    continue
                Z = Z0 - odo[k]
                if Z < 5:
                    continue
                haz = osdar_haz(x)
                if any(abs(math.log(max(o['X'] - 0.07, 1.0) / Z)) < 0.25 for o in haz):
                    continue
                r = frame_llr(cues_as_runtime(view, Z, [o['X'] - 0.07 for o in haz]), joint, width)
                if r is not None:
                    vals[k] = r
            for k in vals:
                if k + lag in vals:
                    pairs.append((vals[k], vals[k + lag]))
    return pairs


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--rg', default=default_root('eval', 'external', 'railgoerl24'))
    ap.add_argument('--osdar', default=default_root('eval', 'external', 'osdar23'))
    ap.add_argument('--extra', required=True)
    ap.add_argument('--geo', default=os.path.join(PKG, 'eval', 'out', 'cue_refit_geometry.json'))
    ap.add_argument('--osdar-per-frame', type=int, default=60)   # amendment A1(a)
    ap.add_argument('--out', default=os.path.join(PKG, 'solution_v21', 'cue_llr.json'))
    ap.add_argument('--md', default=os.path.join(PKG, 'eval', 'out', 'cue_refit_fit.md'))
    a = ap.parse_args()
    geo = json.load(open(a.geo, encoding='utf-8'))

    S = load_rg(a.rg, a.extra, geo)
    So, seqs = load_osdar(a.osdar, a.osdar_per_frame)
    S += So
    set_geom()
    res, pick, fo = cross_validate(S)
    n, kc, kw = counts(S)
    joint, width = table_from(n, kc, kw, pick['a'], pick['c'], pick['m'])

    # kappa
    p1 = h1_pairs(a.rg, a.extra, geo, joint, width, 15)
    p1b = h1_pairs(a.rg, a.extra, geo, joint, width, 30)
    p0 = h0_pairs_osdar(seqs, joint, width)
    set_geom()
    r1, r1raw, n1p = resid_rho(p1); r1b, r1braw, n1bp = resid_rho(p1b); r0, r0raw, n0p = resid_rho(p0)
    r1_02 = math.copysign(abs(r1) ** (5 / 15), r1) if not math.isnan(r1) else float('nan')
    r1_02_30 = math.copysign(abs(r1) ** (6 / 15), r1) if not math.isnan(r1) else float('nan')
    use = [r for r, k in ((r0, n0p), (r1_02, n1p)) if k >= 30 and not math.isnan(r)]
    if not use:
        raise SystemExit('kappa: neither hypothesis has 30 pairs')
    rho = max(use)
    kappa = (1 - rho) / (1 + rho)

    table = {'tiers': TIERS, 'joint': {}, 'width': {}, 'counts': {},
             'source': ('eval/fit_cue_llr_external.py (pre-registered in eval/out/cue_refit_prereg.md): external data only. '
                        'H1 RailGoerl24 on-band persons (39 clean scenarios, native + 2x2/3x3/4x4 scale mosaics); H0 random '
                        'clear ranges in the same frames/tiles and in 11 OSDaR23 sequences. '
                        f"Shrinkage {pick['a']} pseudo-counts, clip +-{pick['c']}, min count {pick['m']} chosen by grouped "
                        f"5-fold CV balanced log-loss ({pick['loss']:.4f})."),
             'cv_choice': pick}
    for t in range(len(TIERS)):
        table['joint'][str(t)] = {c: round(float(joint[t, j]), 3) for j, c in enumerate(CELLS)}
        table['width'][str(t)] = {w: round(float(width[t, j]), 3) for j, w in enumerate(WIDTHS)}
        table['counts'][str(t)] = {'h0': int(n[t, 0]), 'h1': int(n[t, 1])}
    table['kappa'] = round(kappa, 4)
    table['kappa_note'] = (f'(1-rho)/(1+rho), rho = max(rho_H0, rho_H1) at 200 ms of the residual per-frame llr: '
                           f'H0 OSDaR23 fixed places lag 0.2 s rho {r0:.3f} (n {n0p}); H1 RailGoerl24 persons lag 15 '
                           f'frames rho {r1:.3f} (n {n1p}) -> 200 ms at 25 fps {r1_02:.3f}')
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    json.dump(table, open(a.out, 'w', encoding='utf-8'), indent=1)
    with gzip.open(a.md.replace('cue_refit_fit', 'cue_refit_samples')[:-3] + '.json.gz', 'wt', encoding='utf-8') as fh:
        json.dump(S, fh)

    # report
    old = json.load(open(os.path.join(PKG, 'solution_v16', 'cue_llr.json'), encoding='utf-8'))
    L = ['# Cue table and kappa refit on external data (generated by eval/fit_cue_llr_external.py)', '',
         'Pre-registration: `eval/out/cue_refit_prereg.md` (frozen). The ride is not used.', '',
         f'Samples: {sum(s["h"] == 1 for s in S)} H1 (RailGoerl24 on-band persons), {sum(s["h"] == 0 for s in S)} H0 '
         f'({sum(s["h"] == 0 and s["src"] == "rg" for s in S)} RailGoerl24, {sum(s["h"] == 0 and s["src"] == "os" for s in S)} OSDaR23); '
         f'{len(set(s["g"] for s in S))} groups.', '',
         '## Samples per tier and scale', '',
         '| tier | person px | H1 native / 2x2 / 3x3 / 4x4 | H0 RailGoerl24 | H0 OSDaR23 | blob seen H1 | blob seen H0 RG24 | blob seen H0 OSDaR | person blob H0 RG24 | person blob H0 OSDaR |',
         '|---|---|---|---|---|---|---|---|---|---|']
    rate = lambda X, f_: (f'{np.mean([f_(s) for s in X]):.3f}' if X else '-')
    for t in range(len(TIERS)):
        h1 = [s for s in S if s['t'] == t and s['h'] == 1]
        h0r = [s for s in S if s['t'] == t and s['h'] == 0 and s['src'] == 'rg']
        h0o = [s for s in S if s['t'] == t and s['h'] == 0 and s['src'] == 'os']
        hi = TIERS[t + 1] if t + 1 < len(TIERS) else None
        L.append(f'| {t} | {TIERS[t]:g}-{hi if hi else "inf"} | ' + ' / '.join(str(sum(s['s'] == k for s in h1)) for k in (1, 2, 3, 4)) +
                 f' | {len(h0r)} | {len(h0o)} | {rate(h1, lambda s: not s["cell"].startswith("none"))} | '
                 f'{rate(h0r, lambda s: not s["cell"].startswith("none"))} | {rate(h0o, lambda s: not s["cell"].startswith("none"))} | '
                 f'{rate(h0r, lambda s: s["cell"].startswith("person"))} | {rate(h0o, lambda s: s["cell"].startswith("person"))} |')
    L += ['', '## Cross-validation (grouped 5-fold, balanced log-loss per tier, prior 0)', '',
          f"Chosen: shrinkage a = {pick['a']}, clip c = ±{pick['c']}, min count m = {pick['m']}: CV loss {pick['loss']:.4f} "
          f"(sd over folds {pick['sd']:.4f}; log 2 = 0.6931 is no information).", '',
          '| a | c | m | CV loss | sd |', '|---|---|---|---|---|']
    for r in sorted(res, key=lambda r: r['loss'])[:12]:
        L.append(f"| {r['a']} | {r['c']} | {r['m']} | {r['loss']:.4f} | {r['sd']:.4f} |")
    v16 = [r for r in res if r['a'] == 20 and r['c'] == 3 and r['m'] == 3]
    if v16:
        L += ['', f"v16's setting (a 20, c 3, m 3) on these data: CV loss {v16[0]['loss']:.4f}."]
    L += ['', '## Table: new (v21) vs v16, per tier (joint cells with any count; width)', '']
    for t in range(len(TIERS)):
        L += [f'### tier {t} (n H0 {int(n[t, 0])}, n H1 {int(n[t, 1])}; v16 had H0 {old["counts"][str(t)]["h0"]}, H1 {old["counts"][str(t)]["h1"]})', '',
              '| cell | H0 share | H1 share | llr v21 | llr v16 |', '|---|---|---|---|---|']
        for j, c in enumerate(CELLS):
            if kc[t, 0, j] + kc[t, 1, j] > 0 or old['joint'][str(t)].get(c, 0):
                L.append(f'| {c} | {kc[t, 0, j] / max(1, n[t, 0]):.3f} | {kc[t, 1, j] / max(1, n[t, 1]):.3f} | '
                         f'{joint[t, j]:+.2f} | {old["joint"][str(t)].get(c, 0):+.2f} |')
        L += ['', 'width v21: ' + ', '.join(f'{w} {width[t, j]:+.2f}' for j, w in enumerate(WIDTHS)) +
              '; v16: ' + ', '.join(f'{w} {old["width"][str(t)].get(w, 0):+.2f}' for w in WIDTHS), '']
    L += ['## kappa', '',
          f'- H0, OSDaR23 fixed places, lag 0.2 s: residual rho {r0:.3f}, raw rho {r0raw:.3f}, n pairs {n0p}',
          f'- H1, RailGoerl24 persons, lag 15 video frames: residual rho {r1:.3f}, raw {r1raw:.3f}, n {n1p}; '
          f'at 200 ms: {r1_02:.3f} (25 fps) / {r1_02_30:.3f} (30 fps)',
          f'- AR(1) check, lag 30 frames: residual rho {r1b:.3f} (n {n1bp}); AR(1) predicts rho(15)^2 = '
          f'{r1 ** 2 if not math.isnan(r1) else float("nan"):.3f}',
          f'- rho* = {rho:.3f} -> **kappa = {kappa:.4f}** (v16: {old["kappa"]}, the lower clip of a fitted 0.013)', '']
    open(a.md, 'w', encoding='utf-8').write('\n'.join(L) + '\n')
    print('\n'.join(L))


if __name__ == '__main__':
    main()
