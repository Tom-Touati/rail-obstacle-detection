"""Switch test, round 2 (user's refinement, 13 Dec 2026): STIFF rails and rail PAIRS.
Built on rail_follow.py (strip of our track, our pair seeded at the bottom by dynamic programming, other ridges traced). New here:
  - stiffness: every rail line is re-fitted as a stiff curve in the METRIC ground frame (lateral metres = band centre + strip offset):
    penalised least squares with a curvature penalty (lambda = (sigma / kappa)^2, sigma 0.03 m, kappa 1/1500 m^-1) and a hard bound
    |curvature| <= 1/150 m^-1 (lambda raised until it holds), robust (Tukey weights, 0.10 m). Points off the curve get no weight, so a rail
    that disappears is interpolated along the curve and a returning piece counts only if it lies on it;
  - our pair = one stiff centre curve with both rails one gauge apart; per row the ridge within 1.5 cells of each stiff rail is its support;
  - ALL pairs: every other traced line is stiff-fitted; two stiff lines one gauge apart (+-0.12 m, spread <= 0.06 m) over >= 8 m are a pair;
  - a pair whose centre stays parallel to ours (|slope| < 1/80) is a parallel track; one that converges is fitted with the turnout arc
    |d| = (z - z_t)^2 / 2R on its centre offset d from our centre: START (blade tips) = z_t, END = where |d| = 3.5 m (a track clear);
  - per-picture spans are accumulated through the video as before (rails39.RailSpans, >= 3 looks).
python rail_stiff.py OUT_DIR PACKAGE...  -> OUT_DIR/h_<package>.json (scored by score39.py). Never reads evaluate.py."""
import json, os, sys, time
import cv2
import numpy as np
os.environ.setdefault('R_ZMAX', '300')
import rails39 as R
HALF_W = float(os.environ.get('S_HALF', '6.5'))   # m either side of our band the strip covers (R: a neighbouring track's far rail lies at 3.5 + 0.72 m at its clear point)
R.HALF = HALF_W; R.NX = int(2 * HALF_W / R.DX); R.XS = (np.arange(R.NX) + 0.5) * R.DX - HALF_W
import rail_follow as F
F.HALF = HALF_W

DS, DX, GAUGE = R.DS, R.DX, R.GAUGE
SIG, KAP, KMAX = 0.03, 1 / 1500.0, 1 / 150.0     # m point noise, typical / largest curvature (R: tightest turnout radius about 150-200 m)
TUK = 0.10                                       # m Tukey cut for the robust fit (R: a flank or a neighbouring rail head is >= 0.1 m away)
BLK = 1.0                                        # m per node of the stiff curve
PAIR_TOL, PAIR_SD, PAIR_MIN = 0.12, 0.06, 8.0    # m gauge tolerance, spread, overlap of a pair (R: as rails39 own_rails 0.15; 8 m = several sleepers)
PAR = 1 / 80.0                                   # relative slope under which a pair is parallel (R: rails39 SLOPE lower bound)
CLEAR = 3.5                                      # m between track centres where the other track is clear (R: rails39 D_END + gauge)
TIPS_EXT = float(os.environ.get('S_EXT', '40'))    # m the arc may be extrapolated from the seen part of the pair to the tips (set on tuning: 40 gave yard tips +0.4 / -8.6 against +12 / +21 with 60)
SINGLE = int(os.environ.get('S_SINGLE', '0'))     # 1 (off; tuning: more false spans on x_rg55, worse yard tips): also one stiff rail of another track leaving / joining ours (the user's 'or one stiff rail of it')
MODEL = int(os.environ.get('S_MODEL', '0'))       # 1 (off; tuning: worse everywhere): arc or straight leg by residual; END from the measured 3.5 m crossing when seen
RMIN = 100.0                                     # m smallest turnout radius accepted from the arc fit (R: below the 150-200 m physical minimum, for noise)


def stiff_fit(z, y, w, zg):
    """stiff curve on the grid zg through samples (z, y, w); returns (f on zg, final weights per sample)"""
    n = len(zg); wb = np.zeros(n); yb = np.zeros(n); idx = np.clip(np.round((z - zg[0]) / BLK).astype(int), 0, n - 1)
    D = np.zeros((max(n - 2, 0), n))
    for k in range(n - 2): D[k, k:k + 3] = (1, -2, 1)
    D /= BLK ** 2; ww = w.astype(float).copy(); f = np.zeros(n)
    for it in range(4):
        wb[:] = 0; yb[:] = 0; np.add.at(wb, idx, ww); np.add.at(yb, idx, ww * y); m = wb > 0
        if m.sum() < 3: return None, ww
        yb[m] /= wb[m]; lam = (SIG / KAP) ** 2
        for _ in range(4):
            A = np.diag(wb) + lam * D.T @ D + 1e-9 * np.eye(n); f = np.linalg.solve(A, wb * yb)
            if n < 3 or np.abs(D @ f).max() <= KMAX: break
            lam *= 10
        r = (y - f[idx]) / TUK; ww = w * np.where(np.abs(r) < 1, (1 - r ** 2) ** 2, 0.0)
    return f, ww


class Frame:
    """one picture: our stiff pair, all stiff lines and pairs, switch spans"""

    def __init__(self, W, Wm, xb, s_first):
        self.n = n = len(W); self.s_first = s_first; self.xb = xb
        L, xl, xr = F.follow(W, Wm); self.G = F.own_dp.G_far * DX if hasattr(F.own_dp, 'G_far') else GAUGE
        rows = np.arange(n); self.z = rows * DS; zg = np.arange(0, n * DS + BLK, BLK); self.zg = zg
        sl, sr = F.follow.sup['L'], F.follow.sup['R']                                        # supported rows of the DP pair (ridge at the path)
        zz = np.r_[self.z[sl], self.z[sr]]; yy = np.r_[xl[sl] + xb[sl], xr[sr] - self.G + xb[sr]]
        f, _ = stiff_fit(zz, yy, np.ones(len(zz)), zg)
        if f is None: self.ok = False; return
        r = R.ridge(W); near = cv2.dilate((Wm > 127).astype(np.uint8), np.ones((1, 17), np.uint8)) > 0
        Pk = F.peaks_rows(np.where(near, r, 0.0), 0.5 * np.median(np.abs(r[near])) + 1e-6 if near.any() else 1.0)
        for _ in range(2):                                                                   # re-pick: the ridge within 1.5 cells of each stiff rail, then refit
            xls = np.interp(self.z, zg, f) - xb; zz, yy = [], []
            for i in range(n):
                p = (Pk[i] + 0.5) * DX - HALF_W
                for xs, off in ((xls[i], 0.0), (xls[i] + self.G, self.G)):
                    if len(p):
                        j = np.argmin(np.abs(p - xs))
                        if abs(p[j] - xs) <= 1.5 * DX: zz.append(self.z[i]); yy.append(p[j] - off + xb[i])
            if len(zz) < 10: break
            f2, _ = stiff_fit(np.array(zz), np.array(yy), np.ones(len(zz)), zg)
            if f2 is not None: f = f2
        self.ok = True; self.f = f; self.xl = np.interp(self.z, zg, f) - xb; self.xr = self.xl + self.G
        sup = np.zeros(n)
        for z_ in zz: sup[min(n - 1, int(z_ / DS))] = 1
        w5 = int(5 / DS); fr = np.convolve(sup, np.ones(w5) / w5, 'same') >= 0.4; okr = np.nonzero(fr)[0]
        gaps = np.nonzero(np.diff(okr) > int(10 / DS))[0] if len(okr) else []
        self.reach = int(okr[gaps[0]] if len(gaps) else okr[-1]) if len(okr) else 0
        # every other traced line, stiff (lines that need sharp turns lose their points and drop out)
        self.lines = []
        for ii, xx, sg, conn in L:
            zl = ii * DS; zgl = np.arange(zl[0], zl[-1] + BLK, BLK)
            if len(zgl) < 4: continue
            fl, ww = stiff_fit(zl, xx + xb[ii], np.ones(len(ii)), zgl)
            if fl is None or (ww > 0).mean() < 0.6: continue
            xs = np.interp(zl, zgl, fl) - xb[ii]
            d_own = np.minimum(np.abs(xs - self.xl[ii]), np.abs(xs - self.xr[ii]))
            if np.median(d_own) < 0.10: continue                                             # it is one of our own rails (or its flank)
            self.lines.append((ii, xs))
        self.pairs = self.find_pairs(); self.spans = self.switches()
        if SINGLE: self.spans += self.singles()

    def find_pairs(self):
        P = []; Ls = sorted(self.lines, key=lambda t: np.median(t[1]))
        for a in range(len(Ls)):
            for b in range(a + 1, len(Ls)):
                (ia, xa), (ib, xb_) = Ls[a], Ls[b]; com, ja, jb = np.intersect1d(ia, ib, return_indices=True)
                if len(com) * DS < PAIR_MIN * 0.5 or (com[-1] - com[0]) * DS < PAIR_MIN: continue
                sep = xb_[jb] - xa[ja]
                if abs(np.median(sep) - self.G) <= PAIR_TOL and np.std(sep) <= PAIR_SD:
                    rows = np.union1d(ia, ib); c = np.interp(rows, ia, xa + self.G / 2, left=np.nan, right=np.nan)
                    c2 = np.interp(rows, ib, xb_ - self.G / 2, left=np.nan, right=np.nan); c = np.where(np.isnan(c), c2, np.where(np.isnan(c2), c, 0.5 * (c + c2)))
                    P.append(dict(rows=rows, c=c, a=(ia, xa), b=(ib, xb_)))
        return P

    def switches(self):
        """pairs that converge on ours: turnout arc on the centre offset -> START (tips) and END (a track clear)"""
        oc = 0.5 * (self.xl + self.xr); out = []
        for p in self.pairs:
            rows, c = p['rows'], p['c']; d = c - oc[rows]; p['kind'] = 'parallel'
            if np.abs(d).max() < 0.8: p['kind'] = 'ours'; continue
            zr = rows * DS; s, _ = np.polyfit(zr, d, 1)
            if abs(s) < PAR: continue
            k = np.abs(d) > 0.3
            if k.sum() < 8: continue
            q = np.polyfit(zr[k], np.sqrt(np.abs(d[k])), 1)                                    # sqrt|d| = |z - z_t| / sqrt(2R)
            if abs(q[0]) < 1e-6: continue
            zt = -q[1] / q[0]; Rr = 1 / (2 * q[0] ** 2)
            if Rr < RMIN: continue
            o = 1 if np.median(zr[k]) > zt else -1                                              # +1: opens ahead (facing), -1: joins (trailing)
            ze = zt + o * np.sqrt(2 * Rr * CLEAR)
            if MODEL:                                                                        # the pair's straight leg (after the frog) fits a line better than the arc:
                sg = np.sign(np.median(d[k])); ra = np.sqrt(np.mean((np.abs(d[k]) - np.polyval(q, zr[k]) ** 2) ** 2))
                ql = np.polyfit(zr[k], d[k], 1); rl = np.sqrt(np.mean((d[k] - np.polyval(ql, zr[k])) ** 2))
                if rl < ra and abs(ql[0]) >= PAR:
                    zt = -ql[1] / ql[0]; ze = zt + o * CLEAR / abs(ql[0])
                cr = np.nonzero(np.diff(np.sign(np.abs(d) - CLEAR)))[0]                          # END where the pair is SEEN a track clear of ours, if it is
                if len(cr): j = cr[np.argmin(np.abs(zr[cr] - ze))]; ze = float(zr[j])
            near_end = zr[k].min() if o > 0 else zr[k].max()
            if abs(near_end - zt) > TIPS_EXT or zt < -2 or zt > self.n * DS + TIPS_EXT: continue   # the tips lie within TIPS_EXT of where the pair is seen
            p['kind'] = 'switch'; p['zt'] = zt; p['ze'] = ze
            a, b = sorted((zt, ze)); out.append(dict(s0=round(self.s_first + a, 1), s1=round(self.s_first + b, 1), points='s0' if o > 0 else 's1', n=1))
        return out


    def singles(self):
        """one stiff rail of another track that leaves / joins one of our stiff rails (rail_follow's rule on the stiff lines, offsets in gauges)"""
        oc = 0.5 * (self.xl + self.xr); sc = GAUGE / self.G; n = self.n
        Ls = [(ii, (xs - oc[ii]) * sc, 1.0) for ii, xs in self.lines]; xl = np.full(n, -GAUGE / 2); xr = np.full(n, GAUGE / 2)
        ev = sorted(R.switch_rails(Ls, xl, xr), key=lambda e: e['meet']); groups = []; out = []
        for e in ev:
            if groups and groups[-1][0]['opens'] == e['opens'] and (e['meet'] - groups[-1][-1]['meet']) * DS <= R.JOIN: groups[-1].append(e)
            else: groups.append([e])
        for g in groups:
            if len(g) < R.NG or max(e['outd'] for e in g) < F.OUT_MIN: continue
            o = g[0]['opens']; meets = [e['meet'] for e in g]; tips = min(meets) if o > 0 else max(meets)
            e = max(g, key=lambda e: e['outd']); ii, xx = e['line']; ref = xl if e['rail'] == 0 else xr; dd = np.abs(xx - ref[ii]); ss = (ii - tips) * o * DS
            k = (ss > 2) & (dd > 0.15)
            if k.sum() < 8: continue
            Rf = float(np.clip(np.median(ss[k] ** 2 / (2 * dd[k])), 60, 3000)); clear = tips + o * np.sqrt(2 * Rf * CLEAR) / DS
            if (clear - tips) * o * DS < 10 or tips < -2 / DS: continue
            a, b = sorted((tips, clear)); out.append(dict(s0=round(self.s_first + a * DS, 1), s1=round(self.s_first + b * DS, 1), points='s0' if o > 0 else 's1', n=len(g)))
        return out


class StiffSpans(R.RailSpans):
    N_LOOKS = int(os.environ.get('R_NL', '3'))

    def update(self, im, vh, prof, odo, mask):
        self._sp = None; st = F.strip_of(im, vh, prof, odo, self.g); self.fr = None
        if st is None or mask is None: return []
        i0, W, mx, my = st; Wm = cv2.remap(mask, mx, my, cv2.INTER_NEAREST, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
        zz = (i0 + np.arange(len(W))) * DS - odo; cc = mx[:, R.NX // 2] - R.XS[R.NX // 2] * self.g['F_PX'] / zz
        xb = (cc - self.g['U_VP']) * zz / self.g['F_PX']                                      # band centre in lateral metres (metric frame)
        fr = Frame(W, Wm, xb, i0 * DS); self.fr = (fr, i0, mx, my)
        if not fr.ok: return []
        for q in fr.spans:
            tips = q[q['points']]; self.looks.append(dict(q, tips=tips, clear=q['s1' if q['points'] == 's0' else 's0'], z=tips - odo, zc=q['s1' if q['points'] == 's0' else 's0'] - odo, s_far=i0 * DS + len(W) * DS, s_near=i0 * DS))
        self.reach = dict(z_both=round(i0 * DS + fr.reach * DS - odo, 1), pairs=len(fr.pairs), G=int(F.own_dp.G_far))
        return fr.spans


def run(pkn, od):
    pk, g, L = R.packs(pkn); S = StiffSpans(g); H = []; T = []; F.G_HIST.clear()
    for e in L:
        f = pk['frames'][e['k']]; im = cv2.imread(f['img'], cv2.IMREAD_GRAYSCALE)
        if im is None: continue
        m = cv2.imread(F.mask_path(pkn, f), cv2.IMREAD_GRAYSCALE)
        if m is not None and m.shape != im.shape: m = cv2.resize(m, (im.shape[1], im.shape[0]), interpolation=cv2.INTER_NEAREST)
        S.reach = None; t0 = time.perf_counter(); S.update(im.astype(np.float32), e['vh'], e['prof'], e['odo'], m); sp = S.spans(); T.append(1e3 * (time.perf_counter() - t0))
        H.append(dict(k=e['k'], odo=e['odo'], spans=sp, reach=S.reach))
    json.dump(dict(H=H, looks=S.looks, ms=float(np.median(T)), ms_p95=float(np.percentile(T, 95)), line_m=L[-1]['odo'] - L[0]['odo']), open(os.path.join(od, 'h_%s.json' % pkn), 'w', encoding='utf-8'))
    print(pkn, len(H), 'ms median %.0f p95 %.0f' % (np.median(T), np.percentile(T, 95)), 'final', [(s['s0'], s['s1'], s['points'], s['looks']) for s in S.spans()], flush=True)


if __name__ == '__main__':
    os.makedirs(sys.argv[1], exist_ok=True)
    for p in sys.argv[2:]: run(p, sys.argv[1])
