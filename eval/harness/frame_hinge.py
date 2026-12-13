"""User's idea on top of frame_angle.py: (1) clear the gravel with DINO: per picture the strip of dino16 (DINOv3 small, a patch = 1/3 m,
+-2.5 m around our centre line) -> patch embeddings. The external store out/step18/store18_v3.npz holds NO ballast / gravel example (its
'ballast or vegetation' class is empty; 'clear track' is the whole track), so the gravel prototype is self-supervised per recording: the mean
embedding of the strip columns |x| >= 1.8 m over all pictures (shoulder on plain track) against the track prototype |x| <= 0.7 m (rails +
sleepers); a patch nearer the gravel prototype is removed from the filled component. No label used. Beyond the strip (|x| > 2.5 m) nothing can be
classified: the cleaned form is clipped there. (2) Convex hinge on the WIDTH ACROSS THE TRACK per image row (user: y = width across, x = along-track
range of the row): w(z) = full width of the (cleaned) component in metres - 2 BAND, minus the recording's 10 m-bin median (shoulder baseline) over rows 20-120 m is fitted w = c + k max(0, d (z - zb)), d = +1 (rising beyond the
elbow) or -1 (rising towards the train), least squares over the breakpoint zb (1 m grid). Flag when 1/17 <= k <= 1/4 (turnout tangent), the
hinge's squared error < 0.5 x the flat line's, the rising part spans >= 8 m and rises >= 0.3 m. ELBOW = zb (the intersection of the two
tracks = blade-tip end), END = where the rising segment is 1.55 m above flat (outer edge 2.65 m off the axis; for the cleaned form beyond
the strip edge, i.e. extrapolated). Per-picture flags are clustered as in frame_angle.py (>= 4 pictures). Accumulated form (*_acc): median w per 1 m of line from looks at 20-60 m, hinge fitted in
60 m windows every 5 m with the same tests, elbows chained (10 m), >= 2 windows. Both forms are written: raw
(component to +-4 m, as excess.py) and cleaned. python frame_hinge.py <pkg> <span_d0 log> <package json> <unused> <out prefix>"""
import json, sys, os, numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
os.environ.setdefault('D16_MODEL', 'v3')
import frame_angle as FA
from variants import dino16 as D
KMIN, KMAX, RATIO, RISEMIN, LENMIN, KNN, BALLAST = 1 / 17, 1 / 4, 0.5, 0.3, 8.0, 5, 'ballast or vegetation'
LEAVE = ('x_rg46', 'x_rg48', 'x_rg54', 'x_rg57a')
def hinge(z, w):
    o = np.argsort(z); z, w = z[o], w[o]; n = len(z)
    if n < 10: return None
    sse0 = float(((w - w.mean()) ** 2).sum()); best = None
    for d in (1, -1):
        for zb in np.arange(np.ceil(z.min()), np.floor(z.max()) + 1):
            h = np.maximum(0, d * (z - zb)); A = np.stack([np.ones(n), h], 1); sol = np.linalg.lstsq(A, w, rcond=None)[0]; sse = float(((A @ sol - w) ** 2).sum())
            if best is None or sse < best[0]: best = (sse, d, float(zb), float(sol[0]), float(sol[1]))
    sse, d, zb, c, k = best; part = z[d * (z - zb) > 0]; span = float(np.ptp(part)) if len(part) > 1 else 0.0; rise = k * span
    ok = KMIN <= k <= KMAX and sse < RATIO * max(sse0, 1e-9) and span >= LENMIN and rise >= RISEMIN
    return dict(ok=bool(ok), d=d, zb=zb, c=c, k=k, span=span, ratio=sse / max(sse0, 1e-9), ze=zb + d * (FA.XEND - 1.1) / k if k > 0 else float('nan'))
def main(pkn, logp, pkp, storep, outpre):
    G = FA.load(pkn, logp, pkp); BAND, FP, FH = G['BAND'], G['FP'], G['FH']
    dino = D.Dino(); L = [json.loads(l) for l in open(logp, encoding='utf-8')]; per = []; FS = {}
    xs = (np.arange(D.NC) + 0.5) * D.PM - D.HALF_M
    for e in L:                                                                                  # pass 1: strip embeddings
        r_ = G['picture'](e)
        if r_ is None: continue
        vv, z, ds, d, comp, exc, cc, ppm = r_; img = cv2.imread(G['fr'][e['i']]['img'])
        if img is None: continue
        g = dict(V_H=e['vh'], F_PX=FP, F_FOOT=FH); geo = D.geometry(g); uc = np.interp(np.arange(img.shape[0]), vv, cc)
        FS[e['i']] = (D.strip(img, uc, g, geo), geo)
        FS[e['i']] = (dino.feats(FS[e['i']][0]).cpu().numpy().astype(np.float16), geo)
    allF = np.concatenate([F.reshape(-1, F.shape[1], F.shape[2])[:, :, :].reshape(F.shape[0], F.shape[1], -1) for F, _ in FS.values()], 0).astype(np.float32)
    pg = allF[:, np.abs(xs) >= 1.8].reshape(-1, allF.shape[-1]).mean(0); pt = allF[:, np.abs(xs) <= 0.7].reshape(-1, allF.shape[-1]).mean(0)
    pg /= np.linalg.norm(pg); pt /= np.linalg.norm(pt); del allF
    for e in L:                                                                                  # pass 2: clean and measure
        if e['i'] not in FS: continue
        r_ = G['picture'](e); vv, z, ds, d, comp, exc, cc, ppm = r_; F, geo = FS[e['i']]; F = F.astype(np.float32); nr, nc, _ = F.shape
        isb = (F @ pg) > (F @ pt)
        vs = geo[0]; sel = (z >= FA.Z0) & (z <= FA.Z1); rows = np.where(sel)[0]
        pr = np.clip(np.searchsorted(vs, vv[rows]) // D.P, 0, nr - 1)
        jc = np.floor((ds[rows] * D.RES + D.NC * D.P / 2) / D.P).astype(int); inside = (jc >= 0) & (jc < nc) & (np.abs(ds[rows]) <= D.HALF_M)
        bmask = np.zeros_like(inside); jcc = np.clip(jc, 0, nc - 1); bmask = inside & isb[pr[:, None], jcc]
        cl = comp[rows] & inside & ~bmask
        out = {}
        for form, m in (('raw', comp[rows]), ('clean', cl)):
            dd = ds[rows]; hi = np.where(m, dd, -99).max(1); lo = np.where(m, dd, 99).min(1)          # width across the track per image row (metres)
            out[(form, 0)] = np.where(m.any(1), (hi - lo) / 2, np.nan)                          # half width, so 'minus BAND' = excess as one side
        per.append((e, z[rows], out, float(isb.mean())))
    os.makedirs(outpre, exist_ok=True)                                                           # per-row widths for hinge_fit.py (full width = 2 x half)
    np.savez_compressed(os.path.join(outpre, pkn + '_rows.npz'), odo=np.array([p_[0]['odo'] for p_ in per]), i=np.array([p_[0]['i'] for p_ in per]),
                        z=np.array([p_[1] for p_ in per], dtype=object), raw=np.array([2 * p_[2][('raw', 0)] for p_ in per], dtype=object),
                        clean=np.array([2 * p_[2][('clean', 0)] for p_ in per], dtype=object))
    bins = np.arange(FA.Z0, FA.Z1 + FA.BIN, FA.BIN); res = {}
    for form in ('raw', 'clean'):
        base = {}
        for side in (0,):
            acc = [[] for _ in bins]
            for e, z, out, _ in per:
                w = np.maximum(out[(form, side)] - BAND, 0); k = ((z - FA.Z0) // FA.BIN).astype(int)
                for j in range(len(bins)): acc[j] += list(w[(k == j) & ~np.isnan(w)])
            base[side] = np.array([np.median(a) if a else 0.0 for a in acc])
        fits = []
        for e, z, out, fb in per:
            k = np.clip(((z - FA.Z0) // FA.BIN).astype(int), 0, len(bins) - 1)
            for side in (0,):
                w = 2 * (np.maximum(out[(form, side)] - BAND, 0) - base[side][k]); ok = ~np.isnan(w); f = hinge(z[ok], w[ok])
                if f is None: continue
                f.update(i=e['i'], odo=e['odo'], side=side, st=e['odo'] + f['zb'], se=e['odo'] + f['ze'], fb=fb); fits.append(f)
        acc = sorted([f for f in fits if f['ok']], key=lambda f: f['st']); clusters = []
        if acc:
            st = np.array([f['st'] for f in acc]); br = np.where(np.diff(st) > FA.CHAIN)[0] + 1
            for gi in np.split(np.arange(len(acc)), br):
                med = np.median(st[gi]); gi = [j for j in gi if abs(st[j] - med) <= FA.CLUS]
                if len(gi) < FA.NMIN: continue
                mem = [acc[j] for j in gi]
                clusters.append(dict(start=float(np.median([f['st'] for f in mem])), end=float(np.median([f['se'] for f in mem])), n=len(mem),
                                     side=int(np.sign(sum(f['side'] for f in mem)) or 1), members=[dict(i=f['i'], odo=f['odo'], st=f['st'], se=f['se'], side=f['side'], k=f['k']) for f in mem]))
        cells = {}                                                                              # accumulated: width excess per 1 m of line from looks at 20-60 m
        for e, z, out, fb in per:
            k = np.clip(((z - FA.Z0) // FA.BIN).astype(int), 0, len(bins) - 1); w = 2 * (np.maximum(out[(form, 0)] - BAND, 0) - base[0][k])
            for zz, ww in zip(z, w):
                if zz <= 60 and np.isfinite(ww): cells.setdefault(int(e['odo'] + zz), []).append(ww)
        sc = np.array(sorted(cells)); yc = np.array([np.median(cells[c]) for c in sc]); aflags = []
        for s0 in np.arange(sc.min(), sc.max() - 50, 5.0) if len(sc) else []:
            q = (sc >= s0) & (sc < s0 + 60)
            if q.sum() < 30: continue
            f = hinge(sc[q].astype(float), yc[q])
            if f and f['ok']: aflags.append(dict(st=f['zb'], se=f['ze'], k=f['k'], i=int(s0), odo=float(s0), side=0))
        aflags.sort(key=lambda f: f['st']); aclus = []
        if aflags:
            st = np.array([f['st'] for f in aflags]); br = np.where(np.diff(st) > FA.CHAIN)[0] + 1
            for gi in np.split(np.arange(len(aflags)), br):
                if len(gi) < 2: continue
                mem = [aflags[j] for j in gi]; aclus.append(dict(start=float(np.median(st[gi])), end=float(np.median([f['se'] for f in mem])), n=len(mem), side=0, members=mem))
        km = (max(e['odo'] for e, *_ in per) - min(e['odo'] for e, *_ in per) + FA.Z1) / 1000
        R = dict(pk=pkn, form=form, km=round(km, 3), base={str(s): base[s].round(3).tolist() for s in base}, n_frames=len(per), n_acc=len(acc),
                 ballast_frac=float(np.mean([p_[3] for p_ in per])), clusters=clusters, fits=fits)
        os.makedirs(os.path.join(outpre, form), exist_ok=True); json.dump(R, open(os.path.join(outpre, form, pkn + '.json'), 'w', encoding='utf-8'), indent=0)
        os.makedirs(os.path.join(outpre, form + '_acc'), exist_ok=True)
        json.dump(dict(pk=pkn, form=form + '_acc', km=R['km'], clusters=aclus, profile=[sc.tolist(), np.round(yc, 3).tolist()]), open(os.path.join(outpre, form + '_acc', pkn + '.json'), 'w', encoding='utf-8'))
        print(pkn, form + '_acc', [(round(c['start']), round(c['end']), c['n']) for c in aclus], flush=True)
        print(pkn, form, len(per), 'frames', len(acc), 'flags', [(round(c['start']), round(c['end']), c['n']) for c in clusters], 'ballast %.2f' % R['ballast_frac'], flush=True)
if __name__ == '__main__': main(*sys.argv[1:6])
