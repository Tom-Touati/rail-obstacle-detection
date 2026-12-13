"""Independent check of the per-picture switch START / END methods on surveyed OSDaR23 switch cuboids (single frames, no accumulation).
Truth: OSDaR23 lidar cuboids of type 'switch' on our track (|lat_track| <= 1.5 m); span along the track = X -/+ length/2 (assumes the cuboid is
aligned with the track and covers the blade-tip-to-frog region; checked by eye in the picture). Frames whose truth holds no switch on our track
score false flags.
Width profile per picture (excess.py / area40.py FILL=1 form, numbers unchanged): rail mask (M2F 'rail track' score > 127), 15 m slabs, 8-connected
components inside +-6 m of our axis seeded in +-0.9 m, clipped to +-4 m, filled between the outermost pixels; y(z) = full width in metres per row.
Axis and range per row: from the annotated ego track centre line (ego_centre) projected with the sequence's camera (T_cam, K_out); beyond its
reach a quadratic in v and the flat-ground range fitted to the projected points. (This gives the methods the TRUE axis and row range: an
upper bound on what a followed band would give.) Gravel NOT cleared (no DINO prototype in the time box): the raw form.
(a) ELBOW = hinge_fit.py per picture, unchanged: rows 20-120 m, per-sequence 10 m bin median / MAD over all frames of the sequence, convex hinge,
    flag when SSE < 0.5 x flat and >= 5 rising rows above median + 3 sigma; elbow = zb, end = zb + d 1.9 / k.
(b) JUMP = span38.SpanMap(SHAPE=True) fed one picture (odo = 0); nominal per layer = the sequence's 30th percentile of 5 m cell widths over its
    frames (as SpanMap's own nominal); N_MIN = 3 rows per cell (a cell of one picture has rows, not looks; 6 would drop every cell beyond ~70 m).
(c) BUMP = bump() below (user's refinement): total filled width minus the per-range normal, fast rise to a peak, slower exponential decay,
    threshold from the fit; SETTLE = where the decay is back within 1 sigma.
Normal: NORM=seq (default, as specified: same sequence's 10 frames), NORM=pool (all OSDaR frames), NORM=plain (other sequences' frames with no
switch at all: leave-one-sequence-out). Results in out/osdar_switch/.
Detected = a flagged span overlapping truth expanded by 10 m. Errors: near end vs X - L/2, far end vs X + L/2.
python osdar_switch.py <osdar23 dir> <seg dir> <out json>"""
import json, sys, os, glob, numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from variants.span38 import SpanMap
import importlib.util
CORR, WIDE, HALF, SLAB, ZMAX = 4.0, 6.0, 0.9, 15.0, 400.0
Z0, Z1, BIN, RATIO, NSIG, NROW, RISE = 20.0, 120.0, 10.0, 0.5, 3.0, 5, 1.9
OPT = np.array([[0, -1, 0], [0, 0, -1], [1, 0, 0]], float)
LATMAX, MARGIN = 1.5, 10.0


def project(T, K, P):
    R, t = T[:3, :3], T[:3, 3]; po = ((P - t) @ R) @ OPT.T; uv = po[:, :2] / po[:, 2:3]
    return uv @ K[:2, :2].T + K[:2, 2], po[:, 2]


def geometry(T, K, f, H=720):
    ec = np.array(f['ego_centre'] or [], float)
    if len(ec) < 5: return None
    ec = ec[ec[:, 0] > 3]
    uv, dep = project(np.array(T), np.array(K), np.c_[ec, np.zeros(len(ec))])
    v, u, X = uv[:, 1], uv[:, 0], ec[:, 0]
    # flat-ground range model X = a / (v - vh) fitted to the projected points; axis u(v) quadratic in v (far) / interpolated (near)
    sol = np.linalg.lstsq(np.c_[X, np.ones(len(v))], X * v, rcond=None)[0]                          # X v = vh X + a
    vh, a = sol[0], sol[1]
    vv = np.arange(int(np.ceil(vh)) + 3, H); z = a / (vv - vh); ok = (z > 0) & (z <= ZMAX); vv, z = vv[ok], z[ok]
    o = np.argsort(v); p = np.polyfit(v, u, 2)
    cc = np.where((vv >= v.min()) & (vv <= v.max()), np.interp(vv, v[o], u[o]), np.polyval(p, vv))
    return vv, z, cc, vh


def width_profile(m, vv, z, cc, fp):
    H, W = m.shape; ppm = fp / z; U = np.arange(W)[None, :]; ds = (U - cc[:, None]) / ppm[:, None]; d = np.abs(ds)
    sub = m[vv] & (d <= WIDE); comp = np.zeros_like(sub); sl = (z // SLAB).astype(int)
    for b_ in np.unique(sl):
        rr = np.where(sl == b_)[0]; r0, r1 = rr.min(), rr.max() + 1
        nl, lab = cv2.connectedComponents(sub[r0:r1].astype(np.uint8), connectivity=8)
        keep = np.unique(lab[(d[r0:r1] <= HALF) & sub[r0:r1]]); keep = keep[keep > 0]
        comp[r0:r1] = np.isin(lab, keep) & (d[r0:r1] <= CORR)
    has = comp.any(1); lo = np.argmax(comp, 1); hi = W - 1 - np.argmax(comp[:, ::-1], 1)
    comp = has[:, None] & (U >= lo[:, None]) & (U <= hi[:, None]) & (d <= CORR)
    w = comp.sum(1) / ppm
    return np.where(has, w, np.nan), comp


def hinge(z, y):
    o = np.argsort(z); z, y = z[o], y[o]; n = len(z)
    if n < 10: return None
    sse0 = float(((y - y.mean()) ** 2).sum()); best = None
    for d in (1, -1):
        for zb in np.arange(np.ceil(z.min()) + 2, np.floor(z.max()) - 1):
            h = np.maximum(0, d * (z - zb)); A = np.stack([np.ones(n), h], 1); sol = np.linalg.lstsq(A, y, rcond=None)[0]
            if sol[1] <= 0: continue
            sse = float(((A @ sol - y) ** 2).sum())
            if best is None or sse < best[0]: best = (sse, d, float(zb), float(sol[0]), float(sol[1]))
    if best is None: return None
    sse, d, zb, c, k = best; return dict(d=d, zb=zb, c=c, k=k, ratio=sse / max(sse0, 1e-9), ze=zb + d * RISE / k)


def bump(z, r, sig):
    """(c) user's bump model on the TOTAL width residual r = y - per-range median (no band subtraction): fast linear rise over LR m to a PEAK
    at zp, then exponential decay with length TAU > LR back to normal, in either direction along the track (d = +1: decays beyond the peak).
    A least squares per (d, zp, LR, TAU) grid. Threshold from the fit: A >= 3 x the fit's residual noise (robust) and A >= 3 sigma (per-range
    spread), settling distance >= 5 m. SETTLE = where the fitted decay falls to 1 sigma (back to normal) = the location."""
    o = np.argsort(z); z, r = z[o], r[o]; n = len(z)
    if n < 15 or (r > 3 * sig).sum() < 3: return None                       # needs a significant rise first
    best = None
    for d in (1, -1):
        for zp in np.arange(np.ceil(z.min()), np.floor(z.max()) + 1):
            x = d * (z - zp)
            for lr in (1.0, 2.0, 4.0):
                rise = np.clip(1 + x / lr, 0, 1) * (x < 0)
                for tau in (3.0, 5.0, 8.0, 12.0, 18.0, 27.0):
                    if tau <= lr: continue
                    h = rise + np.exp(-np.maximum(x, 0) / tau) * (x >= 0); hh = float(h @ h)
                    if hh < 1e-9: continue
                    A = float(h @ r) / hh
                    if A <= 0: continue
                    sse = float(((r - A * h) ** 2).sum())
                    if best is None or sse < best[0]: best = (sse, d, float(zp), lr, tau, A, h)
    if best is None: return None
    sse, d, zp, lr, tau, A, h = best; res = r - A * h; noise = 1.4826 * float(np.median(np.abs(res - np.median(res))))
    sd = tau * np.log(max(A / sig, 1.0)); zs = zp + d * sd
    ok = A >= 3 * max(noise, 1e-6) and A >= 3 * sig and sd >= 5.0 and z.min() <= zs <= z.max() + 10
    return dict(ok=bool(ok), d=d, zp=zp, lr=lr, tau=tau, A=A, noise=noise, zs=float(zs), near=min(zp, zs), far=max(zp, zs))


def main(root, segd, outp):
    res = []; POOL = os.environ.get('NORM', 'seq') == 'pool'; allper = []
    for tp in sorted(glob.glob(os.path.join(root, '*', 'truth.json'))):
        T = json.load(open(tp, encoding='utf-8')); seq = T['sequence']; FP = T['f_px']; per = []
        for f in T['frames']:
            mp = os.path.join(segd, seq, 'rail', f['frame'][:-4] + '.png'); m = cv2.imread(mp, 0); g = geometry(T['T_cam'], T['K_out'], f)
            if m is None or g is None: continue
            vv, z, cc, vh = g; w, comp = width_profile(m > 127, vv, z, cc, FP)
            sw = [o for o in f['objects'] if o['type'] == 'switch' and o['lat_track'] is not None and abs(o['lat_track']) <= LATMAX]
            per.append(dict(f=f, z=z, w=w, vv=vv, cc=cc, sw=sw))
        if not per: continue
        allper.append((seq, FP, per))
    pooled = [p for _, _, per in allper for p in per]
    for seq, FP, per in allper:
        src = pooled if POOL else per
        if os.environ.get('NORM') == 'plain':                                    # normal = the OTHER sequences' frames with no switch on our track (leave-one-sequence-out)
            src = [p for q, _, pp in allper if q != seq for p in pp if not p['sw'] and not any(o['type'] == 'switch' for o in p['f']['objects'])]
        nb = int((Z1 - Z0) // BIN) + 1; vals = [[] for _ in range(nb)]
        for p in src:
            s = (p['z'] >= Z0) & (p['z'] <= Z1) & np.isfinite(p['w']); k = np.clip(((p['z'] - Z0) // BIN).astype(int), 0, nb - 1)
            for j in range(nb): vals[j] += list(p['w'][s & (k == j)])
        med = np.array([np.median(v) if v else np.nan for v in vals]); sig = np.array([1.4826 * np.median(np.abs(np.array(v) - mm)) if v else np.nan for v, mm in zip(vals, med)])
        cellw = [[], []]
        for p in src:                                                            # sequence nominal for SpanMap (30th pct of 5 m cell mean widths per layer)
            for b, (lo_, hi_) in enumerate(((0, 150), (150, 400))):
                for q in range(int(lo_ // 5), int(hi_ // 5)):
                    s = (p['z'] >= q * 5) & (p['z'] < q * 5 + 5) & np.isfinite(p['w']) & (p['w'] > 0.3)
                    if s.sum() >= 3: cellw[b].append(float(np.mean(p['w'][s])))
        nom = [float(np.percentile(c, 30)) if c else 1.7 for c in cellw]
        for p in per:
            z, y = p['z'], p['w']; s = (z >= Z0) & (z <= Z1) & np.isfinite(y); k = np.clip(((z - Z0) // BIN).astype(int), 0, nb - 1)
            el = None; f_ = hinge(z[s], y[s])
            if f_ is not None:
                rising = f_['d'] * (z[s] - f_['zb']) > 0; sigrows = int(((y[s] > med[k[s]] + NSIG * sig[k[s]]) & rising).sum())
                if f_['ratio'] < RATIO and sigrows >= NROW: el = dict(near=min(f_['zb'], f_['ze']), far=max(f_['zb'], f_['ze']), zb=f_['zb'], ze=f_['ze'], k=f_['k'], d=f_['d'])
            S = SpanMap(SHAPE=True, N_MIN=3); S.nom = list(nom); last = None; prof = []
            for zi, wi in sorted(zip(z[np.isfinite(y)], y[np.isfinite(y)]), reverse=True):
                if last is not None and last - zi < 0.5: continue
                last = zi
                if wi > 0: prof.append([float(zi), float(wi)])
            S.update(prof, 0.0); S.nom = list(nom); S._sp = None
            jp = [dict(near=sp['s0'], far=sp['s1'], shape=sp['shape'], points=sp['points'], peak=sp['peak']) for sp in S.spans()]
            sgm = float(np.nanmedian(sig)); bp = bump(z[s], y[s] - med[k[s]], sgm)
            r = dict(seq=seq, frame=p['f']['frame'], zmin=float(z.min()), bump=bp, bump_flag=bool(bp and bp['ok']), sgm=sgm, med=med.tolist(), sw=[dict(X=o['X'], L=o['size'][0], lat=o['lat_track'], t0=o['X'] - o['size'][0] / 2, t1=o['X'] + o['size'][0] / 2) for o in p['sw']],
                     elbow=el, jump=jp, prof=[[round(float(a), 1), round(float(b), 2)] for a, b in zip(z, y) if np.isfinite(b) and a <= 200][::2])
            res.append(r)
        print(seq, len(per), 'frames  med', np.round(med, 2).tolist(), 'nom', np.round(nom, 2).tolist(), flush=True)
    json.dump(res, open(outp, 'w', encoding='utf-8'))


def score(resp):
    R = json.load(open(resp, encoding='utf-8')); bins = [(0, 20), (20, 60), (60, 120), (120, 200)]; rows = []
    for meth in ('elbow', 'jump', 'bump'):
        tab = {b: [] for b in bins}; pk = {b: [] for b in bins}; ff = 0; nneg = 0; other = {b: [] for b in bins}
        for r in R:
            spans = {'elbow': [r['elbow']] if r['elbow'] else [], 'jump': r['jump'], 'bump': [r['bump']] if r['bump_flag'] else []}[meth]
            if not r['sw']:
                nneg += 1; ff += bool(spans); continue
            for s in r['sw']:
                b = next((b for b in bins if b[0] <= s['X'] < b[1]), None)
                if b is None: continue
                hit = [sp for sp in spans if sp['far'] >= s['t0'] - MARGIN and sp['near'] <= s['t1'] + MARGIN]
                if hit:
                    sp = min(hit, key=lambda sp: abs(sp['near'] - s['t0']) + abs(sp['far'] - s['t1']))
                    tab[b].append((1, sp['near'] - s['t0'], sp['far'] - s['t1'], s['t0'] < r['zmin']))
                    if meth == 'bump': pk[b].append((sp['zp'] - s['t0'], sp['zp'] - s['t1'], sp['zs'] - s['t0'], sp['zs'] - s['t1'], sp['d']))
                else: tab[b].append((0, None, None, s['t0'] < r['zmin']))
        for b in bins:
            t = tab[b]; det = [x for x in t if x[0]]
            e0 = np.array([x[1] for x in det]); e1 = np.array([x[2] for x in det])
            rows.append(dict(method=meth, bin='%d-%d' % b, n=len(t), det=len(det), start_med_abs=float(np.median(np.abs(e0))) if len(det) else None,
                             start_within10=int((np.abs(e0) <= 10).sum()) if len(det) else 0, end_med_abs=float(np.median(np.abs(e1))) if len(det) else None,
                             end_within10=int((np.abs(e1) <= 10).sum()) if len(det) else 0, start_below_frame=sum(x[3] for x in t),
                             start_bias=float(np.median(e0)) if len(det) else None, end_bias=float(np.median(e1)) if len(det) else None))
            if meth == 'bump' and pk[b]:
                a = np.array([x[:4] for x in pk[b]]); rows.append(dict(method='bump_ends', bin='%d-%d' % b, median_peak_minus_t0=float(np.median(a[:, 0])), median_peak_minus_t1=float(np.median(a[:, 1])),
                    median_settle_minus_t0=float(np.median(a[:, 2])), median_settle_minus_t1=float(np.median(a[:, 3])), settle_within10_of_t1=int((np.abs(a[:, 3]) <= 10).sum()),
                    settle_within10_of_t0=int((np.abs(a[:, 2]) <= 10).sum()), peak_within10_of_t1=int((np.abs(a[:, 1]) <= 10).sum()), d=[x[4] for x in pk[b]]))
        rows.append(dict(method=meth, false_flags=ff, negative_frames=nneg))
    return rows


if __name__ == '__main__':
    if sys.argv[1] == 'score':
        for r in score(sys.argv[2]): print(json.dumps(r))
    else: main(*sys.argv[1:4])
