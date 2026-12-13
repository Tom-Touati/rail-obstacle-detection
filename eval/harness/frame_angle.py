"""Per-frame excess geometry (coordinator's idea on the user's excess detector). Per picture, rows 20-120 m only (where a 1:9 diverging track is
resolved): excess.py's filled component around our track; per side and row the OUTER edge |x| of the component; excess width w = outer - BAND
(>= 0). Shoulder subtraction (symmetric baseline): the median w of the same side and 10 m range bin over all pictures of the same recording
(switches are a small part of a recording, so the median is the plain-track shoulder). Corrected outer edge xc = BAND + (w - baseline).
Per side: the longest run of rows with w - baseline > 0.3 m (gaps <= 2 m) is fitted xc = a + b z (z = range along the track). Accepted when
the run spans >= 8 m and 1/17 <= |b| <= 1/4 (turnout geometry: 1:4 to 1:17 tangent incl. the curved closure). TOUCH (start, blade tips) =
where the line meets the band edge xc = BAND; END = where it reaches our rail + 1.9 m (0.75 + 1.9 = 2.65 m off the axis; track centres
3.5-4 m apart). Both in line coordinates s = odo + z. Accumulation over pictures: accepted touches clustered (sorted, chain gap <= 10 m, then
members within 20 m of the cluster median), >= 4 accepted pictures per cluster; start = median touch, end = median end of those members.
Variant FA_MODE=curve (added after seeing that the near part of the excess tapers at 1:30 on the ride: a circular diverging rail
is tangent at the blade tip): fit sqrt(w - baseline) = k z + c on the same run (y = (z - zt)^2 / 2R); accept 150 <= R <= 1200 m (turnout radii
1:6 to 1:18.5); touch = -c/k, end where y reaches 2.65 - BAND. No number fitted on recordings. python frame_angle.py <pkg> <span_d0 log> <package json> <out json>"""
import json, sys, os, runpy, numpy as np
Z0, Z1, BIN, WMIN, RUNMIN, SMIN, SMAX, XEND, GAP, CHAIN, CLUS, NMIN = 20.0, 120.0, 10.0, 0.3, 8.0, 1 / 17, 1 / 4, 2.65, 2.0, 10.0, 20.0, 4
RMIN, RMAX = 150.0, 1200.0                                  # turnout radii 1:6 (~150 m) to 1:18.5 (~1200 m)
MODE = os.environ.get('FA_MODE', 'line')
HERE = os.path.dirname(os.path.abspath(__file__))
def load(pkn, logp, pkp):
    argv = sys.argv; sys.argv = ['x', pkn, logp, pkp, 'none.json']; G = runpy.run_path(os.path.join(HERE, 'excess.py'), run_name='excess'); sys.argv = argv
    return G
def outer_edges(r_):
    vv, z, ds, d, comp, exc, cc, ppm = r_; sel = (z >= Z0) & (z <= Z1); out = {}
    for side in (-1, 1):
        m = comp[sel] & (np.sign(ds[sel]) == side); a = np.where(m, np.abs(ds[sel]), -1.0).max(1)
        out[side] = np.where(a >= 0, a, np.nan)
    return z[sel], out, sel
def fit_side(z, w, base, band):
    wc = w - base; good = np.nan_to_num(wc, nan=-9) > WMIN
    if good.sum() < 5: return None
    o = np.argsort(z); zs, gs, xs = z[o], good[o], (band + wc)[o]; zg, xg = zs[gs], xs[gs]
    br = np.where(np.diff(zg) > GAP)[0] + 1; runs = np.split(np.arange(len(zg)), br)
    rr = max(runs, key=lambda r: zg[r].max() - zg[r].min()); ext = zg[rr].max() - zg[rr].min()
    if ext < RUNMIN or len(rr) < 5: return dict(ok=False, ext=float(ext))
    if MODE == 'curve':                                    # diverging rail on a circular curve from the blade tip: offset y = (z - zt)^2 / 2R
        q = np.sqrt(np.maximum(xg[rr] - band, 0)); k, c = np.polyfit(zg[rr], q, 1)       # sqrt(y) = k z + c, k = +-1/sqrt(2R)
        if k == 0: return dict(ok=False, ext=float(ext))
        R = 1 / (2 * k * k); ok = RMIN <= R <= RMAX; zt = -c / k; ze = zt + np.sign(k) * np.sqrt(XEND - band) / abs(k)
        return dict(ok=bool(ok), a=float(c), b=float(k), R=float(R), z0=float(zg[rr].min()), z1=float(zg[rr].max()), ext=float(ext), zt=float(zt), ze=float(ze))
    b, a = np.polyfit(zg[rr], xg[rr], 1); ok = SMIN <= abs(b) <= SMAX
    zt = (band - a) / b if b != 0 else np.nan; ze = (XEND - a) / b if b != 0 else np.nan
    return dict(ok=bool(ok), a=float(a), b=float(b), z0=float(zg[rr].min()), z1=float(zg[rr].max()), ext=float(ext), zt=float(zt), ze=float(ze))
def run(pkn, logp, pkp):
    G = load(pkn, logp, pkp); BAND = G['BAND']; L = [json.loads(l) for l in open(logp, encoding='utf-8')]; per = []
    for e in L:
        r_ = G['picture'](e)
        if r_ is None: continue
        z, out, _ = outer_edges(r_); per.append((e, z, out))
    bins = np.arange(Z0, Z1 + BIN, BIN); base = {}
    for side in (-1, 1):
        acc = [[] for _ in bins]
        for e, z, out in per:
            w = np.maximum(out[side] - BAND, 0); k = ((z - Z0) // BIN).astype(int)
            for j in range(len(bins)): acc[j] += list(w[(k == j) & ~np.isnan(w)])
        base[side] = np.array([np.median(a) if a else 0.0 for a in acc])
    fr = []
    for e, z, out in per:
        k = np.clip(((z - Z0) // BIN).astype(int), 0, len(bins) - 1)
        for side in (-1, 1):
            w = np.maximum(out[side] - BAND, 0); f = fit_side(z, w, base[side][k], BAND)
            if f is None: continue
            f.update(i=e['i'], odo=e['odo'], side=side)
            if f['ok']: f.update(st=e['odo'] + f['zt'], se=e['odo'] + f['ze'])
            fr.append(f)
    acc = sorted([f for f in fr if f['ok'] and np.isfinite(f['zt']) and -20 <= f['zt'] <= 250], key=lambda f: f['st'])
    clusters = []
    if acc:
        st = np.array([f['st'] for f in acc]); br = np.where(np.diff(st) > CHAIN)[0] + 1
        for g in np.split(np.arange(len(acc)), br):
            med = np.median(st[g]); g = [j for j in g if abs(st[j] - med) <= CLUS]
            if len(g) < NMIN: continue
            mem = [acc[j] for j in g]; ses = np.array([f['se'] for f in mem]); med_e = np.median(ses)
            sides = [f['side'] for f in mem]
            clusters.append(dict(start=float(np.median([f['st'] for f in mem])), end=float(med_e), n=len(mem), side=int(np.sign(sum(sides)) or 1),
                                 members=[dict(i=f['i'], odo=f['odo'], st=f['st'], se=f['se'], side=f['side'], b=f['b']) for f in mem]))
    km = (max(e['odo'] for e, _, _ in per) - min(e['odo'] for e, _, _ in per) + Z1) / 1000
    return dict(pk=pkn, km=round(km, 3), base={str(s): base[s].round(3).tolist() for s in base}, n_frames=len(per), n_fits=len(fr),
                n_acc=len(acc), clusters=clusters, fits=fr)
if __name__ == '__main__':
    pkn, logp, pkp, outp = sys.argv[1:5]; R = run(pkn, logp, pkp)
    json.dump(R, open(outp, 'w', encoding='utf-8'), indent=0)
    print(pkn, R['n_frames'], 'frames', R['n_fits'], 'fits', R['n_acc'], 'accepted', len(R['clusters']), 'clusters', [(round(c['start']), round(c['end']), c['n']) for c in R['clusters']])
