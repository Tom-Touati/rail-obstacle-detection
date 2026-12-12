"""Step 15: is a thing on the rails found as a hole in the rail mask from farther when the SAME segmenter looks at zoomed tiles along our track?
    python zoom15.py seg PACKAGE...          (GPU) per picture: 3 tiles (2 x, 4 x, 8 x; 384 x 384 each, bilinear) cut along our track, segmented in one batch;
                                             the whole-frame mask is read from the store or made with the solution's own pass -> Z15_OUT/<package>/
    python zoom15.py scan PACKAGE...         (CPU) holes and any-object pieces in the whole frame and in every tile, one rule -> Z15_OUT/<package>/cands.json
    python zoom15.py table [PACKAGE...]      detector table, clean-band table, false candidates per minute -> stdout (markdown)
Tile placement is causal and needs no radar: the track axis and the horizon come from the PREVIOUS picture's masks (whole frame + its tiles).
One rule for every view (whole frame = zoom 1), sizes in metres:
    band    per row the run of 'Rail Track' that covers the expected band; width and centre fitted over the view's rows (robust); the band is that fit
    hole    connected not-rail pixels inside the band (its outer 0.1 m left out), at least MIN_ACROSS m across and MIN_HIGH m high (as a standing
            thing at its foot row), and at least 6 x 4 px of the network's input (1.5 x 1 cells of its 1/4-resolution mask); only below the
            top-most rows where half of the band is seen (beyond the mask's end nothing is judged). strict = most of it is not a ground label either.
    piece   connected pixels of any non-background label (the solution's BACKGROUND list) whose foot stands inside the band; same sizes
    range   from the fitted band width at the foot row (Z = f * 1.70 m / width) and from the foot row (Z = F / (row - horizon)); both are stored
Never reads evaluate.py. No radar, no cue of the ride, nothing about persons (the piece is class-free)."""
import glob, json, os, sys, time

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from common import *

sys.path.insert(0, os.path.join(REPO, 'solution_v26'))
OUT = os.environ.get('Z15_OUT', os.path.join(DATA, 'zoom15'))
MASK_RO = os.environ.get('Z15_MASK_RO', '')                      # a second, read-only store of whole-frame masks (labels/, rail/)
S, ZOOMS, BAND_M = 384, tuple(int(x) for x in os.environ.get('Z15_ZOOMS', '2,4,8').split(',')), 1.70
TOP_D = {2: 10.0, 3: 8.0, 4: 6.0, 6: 3.0, 8: 0.0}                               # first row of a tile, in source rows below the horizon
WLIM = {1: (float(os.environ.get('Z15_W1', 12)), 1e9), 2: (60, 300), 3: (60, 300), 4: (60, 300), 6: (50, 300), 8: (40, 300)}      # fitted band width (px of the view) where a view is judged
SIDE_M = 0.4                                                     # a piece's foot may stand this far outside the band (the vehicle is wider than the track)
EDGE_M, MIN_ACROSS, MIN_HIGH, MIN_PX = 0.10, float(os.environ.get('Z15_ACROSS', 0.3)), float(os.environ.get('Z15_HIGH', 0.3)), (6, 4)
GROUND = np.zeros(256, bool); GROUND[[2, 7, 8, 9, 10, 11, 12, 13, 14, 15, 23, 24, 26, 28, 29, 30, 31, 36, 41, 43]] = True      # ground surfaces of Mapillary Vistas (rail included)
BANDS = [(40, 70), (70, 100), (100, 150), (150, 200), (200, 300), (300, 450), (450, 700), (700, 1000)]


def geo(pk):
    import params as P
    g = {k: float(getattr(P, k)) for k in ('F_PX', 'F_TIMES_H', 'CAM_H', 'V_H', 'U_VP', 'BW_SLOPE')}
    g.update({k: float(v) for k, v in pk.get('geometry', {}).items() if k in g}); g['BAND_M'] = g['BW_SLOPE'] * g['CAM_H']; return g      # BAND_M: the mask band's width in metres (1.70 on RailGoerl24's geometry; the ride's own from band_width.json)


def bg_lut():
    import camera
    return camera._bg_lut


# ---------------------------------------------------------------- the band of one view
def runs(row):
    d = np.diff(np.concatenate(([0], row.astype(np.int8), [0]))); return np.nonzero(d == 1)[0], np.nonzero(d == -1)[0]


def rfit(A, y, ridge=None, it=6):
    """Huber least squares on the columns of A"""
    w = np.ones(len(y)); L = np.diag(ridge) if ridge is not None else 0
    for _ in range(it):
        c = np.linalg.solve(A.T @ (A * w[:, None]) + L, A.T @ (w * y)); res = y - A @ c; s = max(1.4826 * np.median(np.abs(res)), 0.5); w = np.minimum(1.0, 1.5 * s / np.maximum(np.abs(res), 1e-9))
    return c


def fit_band(R, c0, w0, tight=False):
    """The band of our track in a view, from its two edges separately (at a switch one edge is merged with the other track and only the free edge is seen).
    Per row: the start of a rail run near the expected left edge, the end of a run near the expected right edge (within 0.3 widths). Each edge = the
    expected edge + a smooth correction fitted to its observations (Huber, ridge towards no correction); an edge with few observations takes the
    other edge's. Two passes. -> (width per row, centre per row, clean rows = one run from edge to edge, both within 0.1 widths of the fit), or None."""
    H = R.shape[0]; X = (np.arange(H, dtype=float) - H / 2) / H; eL, eR = c0 - w0 / 2, c0 + w0 / 2; B = np.stack([np.ones(H), X, X * X], 1)
    tol = 0.15 if tight else 0.3                                # a zoomed tile of a yard is often painted 'rail' from track to track: there the expected band is kept and only close edges move it
    for _ in range(2):
        oL, oR, one = np.full(H, np.nan), np.full(H, np.nan), np.zeros(H, bool)
        for r in range(H):
            w = eR[r] - eL[r]
            if not w >= 3: continue
            s, e = runs(R[r])
            if not len(s): continue
            j, i = int(np.argmin(np.abs(s - eL[r]))), int(np.argmin(np.abs(e - eR[r])))
            if abs(s[j] - eL[r]) <= tol * w: oL[r] = s[j]
            if abs(e[i] - eR[r]) <= tol * w: oR[r] = e[i]
            one[r] = i == j
        kL, kR = ~np.isnan(oL), ~np.isnan(oR)
        if kL.sum() + kR.sum() < 20: return None
        cor = []
        for o, k, e0 in ((oL, kL, eL), (oR, kR, eR)):
            cor.append(rfit(B[k], o[k] - e0[k], ridge=[2.0, 8.0, 1e6] if tight else [0.5, 2.0, 20.0 if np.ptp(np.nonzero(k)[0]) > 0.4 * H else 1e6]) if k.sum() >= 8 else None)
        cor = [c if c is not None else cor[1 - n] for n, c in enumerate(cor)]; eL, eR = eL + B @ cor[0], eR + B @ cor[1]
    wf = np.maximum(eR - eL, 0.0); cf = (eL + eR) / 2; clean = one & kL & kR
    clean[clean] = (np.abs(oL[clean] - eL[clean]) <= 0.1 * wf[clean]) & (np.abs(oR[clean] - eR[clean]) <= 0.1 * wf[clean])
    return wf, cf, clean, (oL, oR)


def tile_geo(k, axis, vh):
    """top-left corner (source px, float) of the tile of zoom k: rows TOP_D[k] .. + S / k below the horizon, centred on the axis at its middle row"""
    y0 = vh + TOP_D[k]; x0 = axis_u(axis, y0 + S / k / 2 - vh) - S / k / 2; return float(x0), float(y0)


def axis_u(axis, d):
    d = np.maximum(np.asarray(d, float), 4.0); return axis[0] + axis[1] * d / 100.0 + axis[2] * 20.0 / d


def axis_fit(pts, uvp, prev):
    """centre observations (d = rows below the horizon, u) of the whole frame and the tiles -> u(d) = a + b d / 100 + c 20 / d (offset, heading, curvature)"""
    if len(pts) < 30: return prev if prev is not None else [uvp, 0.0, 0.0]
    d = np.maximum(pts[:, 0], 4.0); A = np.stack([np.ones(len(d)), d / 100.0, 20.0 / d], 1)
    return [float(x) for x in rfit(A, pts[:, 1], ridge=[0, 0, 1.0 if (d < 40).sum() >= 20 else 1e6])]


def expected(k, x0, y0, axis, vh, bw):
    """expected centre and width per row of a view (k = 1: the whole frame of H rows)"""
    n = S if k > 1 else 720; v = y0 + (np.arange(n) + 0.5) / k - 0.5; d = v - vh
    return k * (axis_u(axis, d) - x0) + (k - 1) / 2.0, np.where(d > 1, k * bw * d, 0.0)


def warp(img, k, x0, y0):
    M = np.array([[k, 0, -k * x0 + (k - 1) / 2.0], [0, k, -k * y0 + (k - 1) / 2.0]], float)
    return cv2.warpAffine(img, M, (S, S), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)


def horizon(wf, clean, vh0, tol=15.0):
    """the horizon row = where the whole-frame band's fitted width runs to zero (a line through the clean rows at least 40 rows below the nominal
    horizon); needs no width in metres. Kept only within tol rows of the nominal horizon."""
    r = np.nonzero(clean)[0]; r = r[r - vh0 >= 40]
    if len(r) < 40 or np.ptp(r) < 80: return vh0
    p = np.polyfit(r, wf[r], 1); v = -p[1] / p[0] if p[0] > 1e-6 else vh0
    return float(v) if abs(v - vh0) <= tol else vh0


def horizon_of(pk, g, wf, clean):
    """external packages: the nominal horizon (their pictures are scaled about a fixed vanishing point). The ride: per picture, where the whole-frame
    band's width runs to zero, plus the solution's own constant c of the band-width model w = bw x rows + c (band_width.json, a label-free artefact
    of the solution), within 25 rows of the calibration's horizon"""
    if 'geometry' in pk: return g['V_H']
    c = json.load(open(os.path.join(REPO, 'solution_v26', 'band_width.json'), encoding='utf-8'))['c_px']; v = horizon(wf, clean, g['V_H'], 40.0) + c / g['BW_SLOPE']
    return float(v) if abs(v - g['V_H']) <= 25 else g['V_H']


def observe(R1, tiles, T_R, axis, vh0, g, pk):
    """clean centre rows of this picture's whole frame and tiles as (d, u), and the picture's horizon"""
    c0, w0 = expected(1, 0, 0, axis, vh0, g['BW_SLOPE']); fb = fit_band(R1, c0, w0); pts = []; vh = g['V_H']
    if fb is not None:
        wf, cf, clean, O = fb; vh = horizon_of(pk, g, wf, clean); r = np.nonzero(clean)[0]; r = r[r - vh >= 30]; pts += [np.stack([r - vh, cf[r]], 1)]
    for (k, x0, y0), R in zip(tiles, T_R):
        c0, w0 = expected(k, x0, y0, axis, vh0, g['BW_SLOPE']); fb = fit_band(R, c0, w0, True)
        if fb is None: continue
        wf, cf, clean, O = fb; r = np.nonzero(clean & (wf >= WLIM[k][0]))[0]
        pts += [np.stack([y0 + (r + 0.5) / k - 0.5 - vh, x0 + (cf[r] + 0.5) / k - 0.5], 1)]
    return (np.concatenate(pts) if pts else np.zeros((0, 2))), vh


def whole_paths(fr):
    st = os.path.splitext(os.path.basename(fr['img']))[0]; c = [(fr['lab'], fr['rail'])] + ([(os.path.join(MASK_RO, 'labels', st + '.png'), os.path.join(MASK_RO, 'rail', st + '.png'))] if MASK_RO else [])
    return next(((a, b) for a, b in c[::-1] if os.path.exists(a) and os.path.exists(b)), None), c[0]


# ---------------------------------------------------------------- GPU: tiles
def seg(names):
    import torch, camera
    net = camera.M2FSegmenter(); t = torch; f = lambda v: t.tensor(v).view(1, 3, 1, 1).to(net.dev); mean, std = f(net.proc.image_mean), f(net.proc.image_std)

    def tiles_net(bgr):
        x = t.from_numpy(np.stack(bgr)[:, :, :, ::-1].copy()).to(net.dev).permute(0, 3, 1, 2).float() / 255; x = (x - mean) / std
        with t.no_grad():
            o = net.model(pixel_values=x.half() if net.dev == 'cuda' else x); c = o.class_queries_logits.float().softmax(-1)[..., :-1]
            m = t.nn.functional.interpolate(o.masks_queries_logits.float(), size=(S, S), mode='bilinear', align_corners=False).sigmoid(); s = t.einsum('bqc,bqhw->bchw', c, m)
            lab = s.argmax(1).to(t.uint8).cpu().numpy(); rail = (s[:, 12].clamp(0, 1) * 255).round().to(t.uint8).cpu().numpy()
        return lab, rail
    for pn in names:
        pk = package(pn); g = geo(pk); d = os.path.join(OUT, pn); os.makedirs(os.path.join(d, 't_lab'), exist_ok=True); os.makedirs(os.path.join(d, 't_rail'), exist_ok=True)
        if os.path.exists(os.path.join(d, 'meta.json')): print(pn, 'done before', flush=True); continue
        axis, vh = [g['U_VP'], 0.0, 0.0], g['V_H']; meta = []; hist = []; t0 = time.time(); made = 0
        for fr in pk['frames']:
            img = cv2.imread(fr['img']); st = os.path.splitext(os.path.basename(fr['img']))[0]; T = [(k,) + tile_geo(k, axis, vh) for k in ZOOMS]
            if net.dev == 'cuda': t.cuda.synchronize()
            a = time.perf_counter(); crops = [warp(img, *q) for q in T]; b = time.perf_counter(); lab, rail = tiles_net(crops)
            if net.dev == 'cuda': t.cuda.synchronize()
            c = time.perf_counter(); cv2.imwrite(os.path.join(d, 't_lab', st + '.png'), np.hstack(list(lab))); cv2.imwrite(os.path.join(d, 't_rail', st + '.png'), np.hstack(list(rail)))
            have, mine = whole_paths(fr); wms = None
            if have is None:
                a2 = time.perf_counter(); L1, R1 = net(dict(image=img))
                if net.dev == 'cuda': t.cuda.synchronize()
                wms = 1e3 * (time.perf_counter() - a2); made += 1
                for pth, x in zip(mine, (L1, R1)): os.makedirs(os.path.dirname(pth), exist_ok=True); cv2.imwrite(pth, x)
            else: R1 = cv2.imread(have[1], cv2.IMREAD_UNCHANGED)
            meta.append(dict(i=fr['i'], stem=st, axis=axis, vh=vh, tiles=T, warp_ms=round(1e3 * (b - a), 2), net_ms=round(1e3 * (c - b), 2), whole_ms=wms and round(wms, 1)))
            pts, v1 = observe(R1 >= 128, T, [x >= 128 for x in rail], axis, vh, g, pk); axis = axis_fit(pts, g['U_VP'], axis); meta[-1]['vh_now'] = v1; hist.append(v1); vh = float(np.median(hist[-5:]))
        save(os.path.join(d, 'meta.json'), meta); nm = np.array([m['net_ms'] for m in meta[3:]])
        print(pn, len(meta), 'pictures', round(time.time() - t0), 's; tile batch median / p95 ms', round(float(np.median(nm)), 1), round(float(np.percentile(nm, 95)), 1), '; whole-frame masks made', made, flush=True)


# ---------------------------------------------------------------- CPU: candidates of one view
def scan_view(R, L, c0, w0, k, x0, y0, g, vh, BG):
    """-> (candidates, per-row state) of a view. A candidate: kind, zoom, ranges, size in metres, box in source pixels, labels inside"""
    fb = fit_band(R, c0, w0, k > 1); H, W = R.shape; BM = g['BAND_M']
    if fb is None: fb = (w0, c0, np.zeros(H, bool), None)            # no rail in this view (a far tile is often not painted 'rail' at all): the expected band still says where a piece stands on our track
    wf, cf, clean, O = fb; rr = np.arange(H); wf = np.maximum(wf, 1e-3); judged = (wf >= WLIM[k][0]) & (wf <= WLIM[k][1]); inband = judged.copy(); xs = np.arange(W)[None, :]
    inner = np.abs(xs - cf[:, None]) <= (0.5 - EDGE_M / BM) * wf[:, None]; full = np.abs(xs - cf[:, None]) <= 0.5 * wf[:, None]
    seen = (R & inner).sum(1) / np.maximum(inner.sum(1), 1); good = (seen >= 0.5) & (wf >= 6); g3 = good.copy(); g3[:-2] &= good[1:-1] & good[2:]; g3[-2:] = False
    reach = int(np.nonzero(g3)[0].min()) if g3.any() else H; judged &= rr >= reach
    vsrc = y0 + (rr + 0.5) / k - 0.5; out = []

    def cand(kind, x, y, wd, ht, m, extra):
        rf = y + ht - 1; ppm = wf[rf] / BM
        if wd < max(MIN_PX[0], MIN_ACROSS * ppm) or ht < max(MIN_PX[1], MIN_HIGH * ppm) or m.sum() < 0.35 * MIN_ACROSS * MIN_HIGH * ppm * ppm: return
        labs = L[y:y + ht, x:x + wd][m]; h = np.bincount(labs, minlength=66); h[12] = 0
        out.append(dict(kind=kind, k=k, z_w=round(float(g['F_PX'] * BM * k / wf[rf]), 1), z_row=round(float(g['F_TIMES_H'] / max(vsrc[rf] + 0.5 / k - vh, 0.5)), 1), lat=round(float((x + wd / 2 - cf[rf]) / ppm), 2), across=round(float(wd / ppm), 2),
                        high=round(float(ht / ppm), 2), area=int(m.sum()), ground=round(float(GROUND[labs].mean()), 2), thing=round(float((~BG[labs]).mean()), 2), top=int(h.argmax()), box=[round(float(x0 + x / k), 1), round(float(y0 + y / k), 1), round(wd / k, 1), round(ht / k, 1)], **extra))
    miss = (inner & ~R & judged[:, None]).astype(np.uint8); n, lab, st, _ = cv2.connectedComponentsWithStats(miss, connectivity=8)
    for i in range(1, n):
        x, y, wd, ht, ar = st[i]
        if ar >= 12: cand('hole', x, y, wd, ht, lab[y:y + ht, x:x + wd] == i, {})
    thing = (~BG[L]).astype(np.uint8); n, lab, st, _ = cv2.connectedComponentsWithStats(thing, connectivity=8)
    for i in range(1, n):
        x, y, wd, ht, ar = st[i]; rf = y + ht - 1
        if ar < 12 or not inband[rf]: continue                  # a piece needs no rail beyond it
        fx = np.nonzero(lab[rf] == i)[0].mean()
        if abs(fx - cf[rf]) <= (0.5 + SIDE_M / BM) * wf[rf]: cand('piece', x, y, wd, ht, lab[y:y + ht, x:x + wd] == i, dict(foot_lat=round(float((fx - cf[rf]) * BM / wf[rf]), 2)))
    return out, dict(vsrc=vsrc, clean=clean & (wf >= WLIM[k][0]) & (wf <= WLIM[k][1]), judged=judged, wf=wf, cf=cf, reach=reach)


def scan_frame(pk, g, m, fr, BG):
    have, _ = whole_paths(fr); d = os.path.join(OUT, pk['name'].split('~')[0])
    if have is None: return None
    L1 = cv2.imread(have[0], cv2.IMREAD_UNCHANGED); R1 = cv2.imread(have[1], cv2.IMREAD_UNCHANGED) >= 128; TL = cv2.imread(os.path.join(d, 't_lab', m['stem'] + '.png'), cv2.IMREAD_UNCHANGED); TR = cv2.imread(os.path.join(d, 't_rail', m['stem'] + '.png'), cv2.IMREAD_UNCHANGED) >= 128
    axis, vh0 = m['axis'], m['vh']; c0, w0 = expected(1, 0, 0, axis, vh0, g['BW_SLOPE']); fb = fit_band(R1, c0, w0); vh = horizon_of(pk, g, fb[0], fb[2]) if fb is not None else g['V_H']
    C, st1 = scan_view(R1, L1, c0, w0, 1, 0.0, 0.0, g, vh, BG); rows = {}
    zb = lambda v: next((j for j, (a, b) in enumerate(BANDS) if v - vh > 0.5 and a <= g['F_TIMES_H'] / (v - vh) < b), None)
    cw = np.zeros(720, bool); cz = np.zeros(720, bool)
    if st1 is not None: cw = st1['clean']
    for j, (k, x0, y0) in enumerate(m['tiles']):
        c0, w0 = expected(k, x0, y0, axis, vh0, g['BW_SLOPE']); Ck, stk = scan_view(TR[:, j * S:(j + 1) * S], TL[:, j * S:(j + 1) * S], c0, w0, k, x0, y0, g, vh, BG); C += Ck
        if stk is not None:
            v = np.round(stk['vsrc'][stk['clean']]).astype(int); cz[v[(v >= 0) & (v < 720)]] = True
    cl = {}
    for v in range(int(vh) + 1, 720):
        b = zb(v)
        if b is not None: q = cl.setdefault(b, [0, 0, 0]); q[0] += 1; q[1] += bool(cw[v]); q[2] += bool(cz[v])
    return dict(i=fr['i'], vh=round(vh, 2), cands=C, clean=cl)


def scan(names, jobs=int(os.environ.get('Z15_JOBS', 4))):
    BG = bg_lut()
    for pn in names:
        pk = package(pn); g = geo(pk); meta = load(os.path.join(OUT, pn, 'meta.json')); t0 = time.time()
        out = [scan_frame(pk, g, m, fr, BG) for m, fr in zip(meta, pk['frames'])]
        save(os.path.join(OUT, pn, f"cands{os.environ.get('Z15_TAG', '')}.json"), out); print(pn, len(out), 'pictures', round(time.time() - t0), 's', sum(len(o['cands']) for o in out if o), 'candidates', flush=True)


# ---------------------------------------------------------------- tables
TOLD = lambda z, F: max(5.0, 0.10 * z, 3.0 * z * z / F)           # on the thing: within 5 m, 10 % or 3 picture rows of foot error (a camera-only range from the foot row; the assignment's 3 % needs the radar)
FAR = lambda z, F: max(15.0, 0.20 * z, 5.0 * z * z / F)           # not on any thing: farther than this from every labelled thing and person
DETS = [(v, k) for k in ('hole', 'strict', 'piece', 'any') for v in ('whole', 'zoom')]
BOTH = [('both', 'hole'), ('both', 'strict'), ('both', 'piece'), ('both', 'any')]
FBANDS = [(40, 100), (100, 200), (200, 400), (400, 700), (700, 1500)]


INFRA = {44, 45, 46, 47, 48, 49, 50}                            # street light, pole, sign frame, utility pole, traffic light, signs: fixed line-side furniture, not a piece
Z_FAR = 1000.0                                                  # a foot row nearer than 10 rows to the horizon gives no range


def is_det(c, view, kind):
    if (c['k'] == 1) != (view == 'whole') and view != 'both': return False
    if c['z_row'] > Z_FAR or (c['kind'] == 'piece' and c['top'] in INFRA): return False
    return dict(hole=c['kind'] == 'hole', strict=c['kind'] == 'hole' and c['ground'] < 0.5, piece=c['kind'] == 'piece', any=c['kind'] == 'piece' or c['ground'] < 0.5)[kind]            # any = a piece or a strict hole: 'something that is neither rail nor ground on our track'


def obj_z(o, fr):
    return o['z'].get(str(fr['i'])) if 'z' in o else o['s'] - fr['odo']


def confirmed(C, pk, F, view, kind):
    """per picture the candidates of a detector that stand at the same place of the line (odometer + range) in at least 3 of the last 4 pictures"""
    hist = []; out = []
    for fc, fr in zip(C, pk['frames']):
        cs = [c for c in (fc['cands'] if fc else []) if is_det(c, view, kind) and c['z_row'] >= 30]; pl = [fr['odo'] + c['z_row'] for c in cs]
        out.append([c for c, q in zip(cs, pl) if sum(any(abs(q - x) <= TOLD(c['z_row'], F) for x in h) for h in hist[-3:]) >= 2]); hist.append(pl)
    return out


def analyse(pn, tag=''):
    import ride_person_metric as M
    pk = package(pn); g = geo(pk); F = g['F_TIMES_H']; C = load(os.path.join(OUT, pn, f'cands{tag}.json')); fr_ = pk['frames']; res = dict(package=pn, things=[], false={}, minutes={}, clean={})
    for fr in fr_: z = fr.get('zone', 'ride'); res['minutes'][z] = res['minutes'].get(z, 0) + 0.2 / 60
    for fc in C:
        for b, q in (fc['clean'] if fc else {}).items(): t = res['clean'].setdefault(b, [0, 0, 0]); t[0] += q[0]; t[1] += q[1]; t[2] += q[2]
    for view, kind in DETS + BOTH:
        K = confirmed(C, pk, F, view, kind); name = f'{view}_{kind}'
        for o in pk['objects']:
            idx = [i for i, fr in enumerate(fr_) if (obj_z(o, fr) or 0) >= 40.0]
            if not idx: continue
            z = [obj_z(o, fr_[i]) for i in idx]; fl = [any(abs(c['z_row'] - zz) <= TOLD(zz, F) for c in K[i]) for i, zz in zip(idx, z)]
            t = next((t for t in res['things'] if t['name'] == o['name']), None)
            if t is None: t = dict(name=o['name'], cls=o['cls'], first_m=round(z[0]), pixels=sorted({fr_[i].get('kind', 'real') for i in idx})); res['things'].append(t)
            t[name] = dict(appears=next((round(zz) for f, zz in zip(fl, z) if f), None), lasting=M.lasting(fl, z)[0], share={f'{a}-{b}': round(float(np.mean([f for f, zz in zip(fl, z) if a <= zz < b])), 2) for a, b in BANDS if sum(a <= zz < b for zz in z) >= 5})
        ev = {}; last = []; sec = {}; pers = 0
        for i, fr in enumerate(fr_):
            real = [obj_z(o, fr) for o in pk['objects']] + list(fr.get('people', [])); real = [x for x in real if x is not None]
            for c in K[i]:
                if any(abs(c['z_row'] - x) <= FAR(x, F) for x in real): continue
                q = fr['odo'] + c['z_row']; zone = fr.get('zone') or ('switch' if at_switch(pk, q) else 'plain'); b = next((f'{a}-{b}' for a, b in FBANDS if a <= c['z_row'] < b), None)
                if b is None: continue
                if c['top'] in (19, 20, 21, 22): zone = 'person-labelled, ' + ('ride' if 'geometry' not in pk else 'external')      # a body: bystanders beside the track, or the ride's workers at a wrong camera range; not checked one by one
                elif 'geometry' not in pk: zone = 'ride ' + zone
                sec.setdefault((zone, b), set()).add(i)
                if not any(abs(q - x) <= TOLD(c['z_row'], F) and i - j <= 5 for x, j in last): ev[(zone, b)] = ev.get((zone, b), 0) + 1
                last = [(x, j) for x, j in last if i - j <= 5 and abs(q - x) > TOLD(c['z_row'], F)] + [(q, i)]
        res['false'][name] = {f'{z}|{b}': [n, round(0.2 * len(sec[(z, b)]), 1)] for (z, b), n in ev.items()}
    if 'geometry' not in pk:                                     # the ride: minutes by where the picture's far view is not known per picture; all minutes are 'ride'
        res['minutes'] = {'ride': len(fr_) * 0.2 / 60}
    return res


def table(names, tag=''):
    R = [analyse(n, tag) for n in names]; f = lambda x: 'never' if x is None else f'{x:.0f}'; out = []
    out.append('| thing | pixels | in view from m | ' + ' | '.join(f'{v} {k}' for v, k in DETS) + ' | ' + ' | '.join(f'whole + zoom {k}' for _, k in BOTH) + ' |'); out.append('|---' * (3 + len(DETS) + len(BOTH)) + '|')
    for r in R:
        for t in r['things']:
            out.append(f"| {t['name']} | {'/'.join(t['pixels'])} | {t['first_m']} | " + ' | '.join(f"{f(t[f'{v}_{k}']['appears'])} / {f(t[f'{v}_{k}']['lasting'])}" for v, k in DETS + BOTH) + ' |')
    out.append(''); out.append('Share of the pictures of a distance band with a confirmed candidate on the thing: whole any -> whole + zoom any'); out.append('| thing | ' + ' | '.join(f'{a}-{b} m' for a, b in BANDS) + ' |'); out.append('|---' * (1 + len(BANDS)) + '|')
    for r in R:
        for t in r['things']: out.append(f"| {t['name']} | " + ' | '.join(f"{t['whole_any']['share'][f'{a}-{b}']:.2f} -> {t['both_any']['share'][f'{a}-{b}']:.2f}" if f'{a}-{b}' in t['whole_any']['share'] else '-' for a, b in BANDS) + ' |')
    out.append(''); out.append('False confirmed candidates: events (seconds) per minute of that zone, by distance band'); zones = sorted({z for r in R for z in r['minutes']})
    out.append('| detector | zone (minutes) | ' + ' | '.join(f'{a}-{b} m' for a, b in FBANDS) + ' | all distances |'); out.append('|---' * (3 + len(FBANDS)) + '|'); rm = sum(r['minutes'].get('ride', 0) for r in R); xm = sum(v for r in R for z, v in r['minutes'].items() if z != 'ride')
    ZN = [(z, z, sum(r['minutes'].get(z, 0) for r in R)) for z in zones if z != 'ride'] + ([('ride plain', 'ride, place not at a switch', rm), ('ride switch', 'ride, place at a switch', rm), ('person-labelled, ride', 'ride, labelled as a body', rm)] if rm else []) + [('person-labelled, external', 'external, labelled as a body', xm)]
    for v, k in DETS + BOTH:
        for zn, label, mn in ZN:
            if not mn: continue
            cell = []; tn = ts = 0
            for a, b in FBANDS:
                n = sum(r['false'][f'{v}_{k}'].get(f'{zn}|{a}-{b}', [0, 0])[0] for r in R); sc = sum(r['false'][f'{v}_{k}'].get(f'{zn}|{a}-{b}', [0, 0])[1] for r in R); tn += n; ts += sc
                cell.append(f'{n / mn:.1f} ({sc / mn:.1f} s)')
            out.append(f'| {v} {k} | {label} ({mn:.1f}) | ' + ' | '.join(cell) + f' | {tn / mn:.1f} ({ts / mn:.1f} s) |')
    out.append(''); out.append('Rows of our track with a clean band (one rail run from edge to edge, both edges within 0.1 widths of the fit), share of all rows of that distance'); out.append('| view | ' + ' | '.join(f'{a}-{b} m' for a, b in BANDS) + ' |'); out.append('|---' * (1 + len(BANDS)) + '|')
    for j, nm in ((1, 'whole frame'), (2, 'zoomed tiles')):
        out.append(f'| {nm} | ' + ' | '.join((lambda n, c: f'{100 * c / n:.0f} %' if n else '-')(sum(r['clean'].get(str(b), [0, 0, 0])[0] for r in R), sum(r['clean'].get(str(b), [0, 0, 0])[j] for r in R)) for b in range(len(BANDS))) + ' |')
    return '\n'.join(out), R


# ---------------------------------------------------------------- picture
GRID = [('bicycle rg12', ['x_rg12_A', 'x_rg12_B'], 'bicycle'), ('bicycle rg13', ['x_rg13_A', 'x_rg13_B'], 'bicycle'), ('wheelchair rg12', ['x_rg12_A', 'x_rg12_B'], 'wheelchair'), ('box rg11', ['x_rg11_A', 'x_rg11_B'], 'box'), ('ride tripod', ['ride'], 'tripod')]
GRID_M = [60, 100, 150, 200, 300]


def panel(img, R, L, cands, k, x0, y0, win, BG, n=300):
    """a window of the source picture (wx0, wy0, size) enlarged to n x n, with the mask of one view (nearest neighbour: its real resolution) and that view's candidates outlined"""
    wx, wy, ws = win; sc = n / ws; A = np.array([[sc, 0, -sc * wx + (sc - 1) / 2], [0, sc, -sc * wy + (sc - 1) / 2]], float); o = cv2.warpAffine(img, A, (n, n), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    T = np.array([[sc / k, 0, sc * (x0 + 0.5 / k - 0.5 - wx) + (sc - 1) / 2], [0, sc / k, sc * (y0 + 0.5 / k - 0.5 - wy) + (sc - 1) / 2]], float)
    r = cv2.warpAffine(R.astype(np.uint8), T, (n, n), flags=cv2.INTER_NEAREST) > 0; th = cv2.warpAffine((~BG[L]).astype(np.uint8), T, (n, n), flags=cv2.INTER_NEAREST) > 0
    o[r] = (0.72 * o[r] + 0.28 * np.array([0, 230, 0])).astype(np.uint8); o[th] = (0.6 * o[th] + 0.4 * np.array([0, 220, 255])).astype(np.uint8)
    for c in cands:
        if (c['k'] == 1) != (k == 1) or (k > 1 and c['k'] != k): continue
        x, y, w, h = c['box']; cv2.rectangle(o, (int(sc * (x - wx)), int(sc * (y - wy))), (int(sc * (x + w - wx)), int(sc * (y + h - wy))), (0, 0, 255) if c['kind'] == 'hole' else (0, 255, 255), 2)
    return o


def picture(out):
    BG = bg_lut(); rows = []; n = 300
    for title, pks, cls in GRID:
        cells = []
        for zt in GRID_M:
            best = None
            for pn in pks:
                pk = package(pn); o = next(x for x in pk['objects'] if x['cls'] == cls); zz = [(abs((obj_z(o, fr) or -1e9) - zt), fr['i']) for fr in pk['frames']]; e, i = min(zz)
                if e <= 0.03 * zt and best is None: best = (pk, o, i)
            if best is None: cells.append(np.full((n + 20, 2 * n, 3), 40, np.uint8)); cv2.putText(cells[-1], f'{title} {zt} m: not in the packages', (8, 150), 0, 0.5, (255, 255, 255), 1); continue
            pk, o, i = best; pn = pk['name']; g = geo(pk); m = load(os.path.join(OUT, pn, 'meta.json'))[i]; fc = load(os.path.join(OUT, pn, 'cands.json'))[i]; fr = pk['frames'][i]; z = obj_z(o, fr); img = cv2.imread(fr['img']); have, _ = whole_paths(fr)
            L1 = cv2.imread(have[0], cv2.IMREAD_UNCHANGED); R1 = cv2.imread(have[1], cv2.IMREAD_UNCHANGED) >= 128; TL = cv2.imread(os.path.join(OUT, pn, 't_lab', m['stem'] + '.png'), cv2.IMREAD_UNCHANGED); TR = cv2.imread(os.path.join(OUT, pn, 't_rail', m['stem'] + '.png'), cv2.IMREAD_UNCHANGED) >= 128
            vh = fc['vh']; vf = vh + g['F_TIMES_H'] / z; ppm = g['F_PX'] / z; ws = 4.0 * ppm; win = (axis_u(m['axis'], vf - m['vh']) - ws / 2, vf - 0.7 * ws, ws); wb = g['BAND_M'] * ppm
            j = max([q for q, (k, _, _) in enumerate(m['tiles']) if k * wb <= WLIM[k][1] and m['tiles'][q][2] <= vf - 0.25 * ws], default=0); k, x0, y0 = m['tiles'][j]
            on = [c for c in fc['cands'] if abs(c['z_row'] - z) <= TOLD(z, g['F_TIMES_H'])]; say = lambda w: '+'.join(sorted({c['kind'] for c in on if (c['k'] == 1) == w})) or 'nothing'
            a = panel(img, R1, L1, fc['cands'], 1, 0.0, 0.0, win, BG, n); b = panel(img, TR[:, j * S:(j + 1) * S], TL[:, j * S:(j + 1) * S], fc['cands'], k, x0, y0, win, BG, n); head = np.full((20, 2 * n, 3), 25, np.uint8)
            cv2.putText(head, f"{title} {z:.0f} m ({fr.get('kind', 'real')}) | whole frame: {say(True)} | zoom {k} x: {say(False)}", (4, 14), 0, 0.42, (255, 255, 255), 1, cv2.LINE_AA); cells.append(np.vstack([head, np.hstack([a, b])]))
        rows.append(np.hstack(cells))
    leg = np.full((26, rows[0].shape[1], 3), 25, np.uint8); cv2.putText(leg, 'Each pair: the same 4 m x 4 m window around the thing. Left = whole-frame mask, right = mask of the zoomed tile. Green = Rail Track label, yellow = any non-background label, red box = hole, yellow box = piece (boxes of that view only).', (6, 18), 0, 0.5, (255, 255, 255), 1, cv2.LINE_AA)
    cv2.imwrite(out, np.vstack([leg] + rows), [cv2.IMWRITE_JPEG_QUALITY, 88])


if __name__ == '__main__':
    if sys.argv[1] == 'seg': seg(sys.argv[2:])
    elif sys.argv[1] == 'scan': scan(sys.argv[2:])
    elif sys.argv[1] == 'table':
        txt, R = table([a for a in sys.argv[2:] if '=' not in a], dict(a.split('=') for a in sys.argv[2:] if '=' in a).get('tag', '')); print(txt)
    elif sys.argv[1] == 'picture': picture(sys.argv[2])
