"""Main form of the user's convex / elbow rule, on frame_hinge.py's per-row widths (no expected band anywhere). y = FULL width across the track
of the (DINO-cleaned, or raw) filled component in that image row, in metres; x = the row's range z (calibration), line coordinate s = odo + z.
Normal width at a distance: per recording and 10 m range bin, median and MAD of y over all pictures (sigma = 1.4826 MAD).
Per picture, rows 20-120 m: hinge y = c + k max(0, d (z - zb)), k > 0 (convex), d = +-1, least squares over zb (1 m grid). FLAG when
(a) the hinge's squared error < 0.5 x the flat line's, and (b) at least 5 rows on the rising side are above median + 3 sigma of their bin.
ELBOW = zb (the intersection of the two tracks, blade-tip end); END = where the rising segment is 1.9 m above c (the second track's rail 1.9 m
beyond ours). Flags clustered as frame_angle.py (chain 10 m, within 20 m of the median, >= 4 pictures).
Accumulated form: per 1 m of line, median of (y - bin median) from looks at 20-60 m; hinge in 60 m windows every 5 m, flagged by the same (a)
and (b) with sigma = median sigma of the 20-60 m bins; elbows chained (10 m), >= 2 windows.
python hinge_fit.py <rows dir> <out dir>"""
import json, sys, os, glob, numpy as np
Z0, Z1, BIN, RATIO, NSIG, NROW, RISE, CHAIN, CLUS, NMIN = 20.0, 120.0, 10.0, 0.5, 3.0, 5, 1.9, 10.0, 20.0, 4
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
    sse, d, zb, c, k = best; return dict(d=d, zb=zb, c=c, k=k, ratio=sse / max(sse0, 1e-9), ze=zb + d * RISE / k, side=d * 1.0)
def cluster(acc, nmin):
    acc = sorted(acc, key=lambda f: f['st']); out = []
    if not acc: return out
    st = np.array([f['st'] for f in acc]); br = np.where(np.diff(st) > CHAIN)[0] + 1
    for g in np.split(np.arange(len(acc)), br):
        med = np.median(st[g]); g = [j for j in g if abs(st[j] - med) <= CLUS]
        if len(g) < nmin: continue
        mem = [acc[j] for j in g]
        out.append(dict(start=float(np.median([f['st'] for f in mem])), end=float(np.median([f['se'] for f in mem])), n=len(mem), side=0, members=mem))
    return out
RD, OD = sys.argv[1:3]
for path in sorted(glob.glob(os.path.join(RD, '*_rows.npz'))):
    pk = os.path.basename(path)[:-9]; R = np.load(path, allow_pickle=True)
    for form in ('raw', 'clean'):
        Z = [np.asarray(a, float) for a in R["z"]]; Y = [np.asarray(a, float) for a in R[form]]; nb = int((Z1 - Z0) // BIN) + 1; vals = [[] for _ in range(nb)]
        for z, y in zip(Z, Y):
            k = np.clip(((z - Z0) // BIN).astype(int), 0, nb - 1); ok = np.isfinite(y)
            for j in range(nb): vals[j] += list(y[ok & (k == j)])
        med = np.array([np.median(v) if v else np.nan for v in vals]); sig = np.array([1.4826 * np.median(np.abs(np.array(v) - m)) if v else np.nan for v, m in zip(vals, med)])
        flags = []; cells = {}
        for odo, i, z, y in zip(R['odo'], R['i'], Z, Y):
            k = np.clip(((z - Z0) // BIN).astype(int), 0, nb - 1); ok = np.isfinite(y)
            for zz, rr in zip(z[ok & (z <= 60)], (y - med[k])[ok & (z <= 60)]): cells.setdefault(int(odo + zz), []).append(rr)
            f = hinge(z[ok], y[ok])
            if f is None: continue
            rising = f['d'] * (z[ok] - f['zb']) > 0; sigrows = int(((y[ok] > med[k[ok]] + NSIG * sig[k[ok]]) & rising).sum())
            if f['ratio'] < RATIO and sigrows >= NROW: flags.append(dict(i=int(i), odo=float(odo), st=float(odo + f['zb']), se=float(odo + f['ze']), k=f['k'], d=f['d'], sigrows=sigrows))
        sg = float(np.nanmedian(sig[:4])); sc = np.array(sorted(cells)); yc = np.array([np.median(cells[c]) for c in sc]); aw = []
        for s0 in (np.arange(sc.min(), sc.max() - 50, 5.0) if len(sc) else []):
            q = (sc >= s0) & (sc < s0 + 60)
            if q.sum() < 30: continue
            f = hinge(sc[q].astype(float), yc[q])
            if f is None: continue
            rising = f['d'] * (sc[q] - f['zb']) > 0
            if f['ratio'] < RATIO and int(((yc[q] > NSIG * sg) & rising).sum()) >= NROW: aw.append(dict(i=int(s0), odo=float(s0), st=f['zb'], se=f['ze'], k=f['k'], d=f['d']))
        km = (R['odo'].max() - R['odo'].min() + Z1) / 1000
        for name, cl, extra in ((form, cluster(flags, NMIN), dict(n_flags=len(flags), med=med.round(3).tolist(), sig=sig.round(3).tolist())),
                                (form + '_acc', cluster(aw, 2), dict(n_windows=len(aw), profile=[sc.tolist(), np.round(yc, 3).tolist()]))):
            os.makedirs(os.path.join(OD, name), exist_ok=True)
            json.dump(dict(pk=pk, form=name, km=round(km, 3), clusters=cl, **extra), open(os.path.join(OD, name, pk + '.json'), 'w', encoding='utf-8'))
            print(pk, name, [(round(c['start']), round(c['end']), c['n']) for c in cl])
