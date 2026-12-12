"""Step 9 (the user's design): a layered track model. The rail and the ground are the expected layer, kept in TRACK coordinates; an object is a
layer on top that persists at one track position. Study as a detector; no evaluate.py, no HELD, the ride only as a report.
  track grid   along-track s = odometer + distance ahead (DS m per cell), lateral x = metres from our track's axis (+-HALF m, DX m per cell)
  axis         the PREVIOUS picture's centre line of the rail mask (region.centre_line), carried forward in track coordinates: the marker
               needs this picture, the calibration, the odometer and the last picture's axis, not this picture's segmenter output
  strip        this picture's ground plane sampled on the grid: row v = v_h + F_FOOT / Z, column u = u_vp + (axis(s) + x) F / Z.
               A row of the picture covers Z^2 / F_FOOT metres of track (its footprint): 0.07 m at 28 m, 0.9 m at 100 m on the ride
  expected     per cell the median of the same cell in up to N_REF earlier pictures taken from other places (at least BASE_MIN m apart),
               both blurred along the track to the coarser footprint. Where no earlier picture reaches: no expectation (far end)
  register     the new strip is shifted against the expectation: a pitch offset (rows) and a yaw (lateral shift growing with distance),
               picked from a small grid to minimise the residual on the near half
  residual     |new - expected| over the three colours after a gain per distance band, divided by (NOISE + GRAD * lateral gradient of
               the expectation), so that a rail displaced by a fraction of a cell does not count
  height cue   a flat thing is part of the expectation from its first sight: residual 0 (FLAT / expected). A thing of height h standing
               at distance Z covers the ground from Z to Z hc / (hc - h); as the train moves d the far end comes nearer by d h / (hc - h):
               a streak along the track with a fixed near end (the foot) whose content slides. Its residual does not vanish.
  object layer residual accumulated in track coordinates (decay DECAY per picture taken from a new place); region = connected cells above
               LEVEL, at least MIN_AREA m2; steady = overlapping a region of 2 of the previous 3 pictures. Foot = the region's near end;
               back-projected into the picture as an ellipse from the foot row up to the row of the far end
    python layer9.py OUT_DIR PACKAGE...            -> OUT_DIR/layer9_<package>.npz (regions per picture), ms per stage
    python layer9.py OUT_DIR --table               -> the detector table (pictures marked / present per thing and size bin), false regions
    python layer9.py OUT_DIR --picture OUT.jpg     -> expected | new | residual | object layer for chosen pictures"""
import collections, glob, json, os, sys, time

import cv2
import numpy as np

DS, DX, HALF = 0.1, 0.04, 2.5
NX = int(round(2 * HALF / DX))
FP_MAX = float(os.environ.get('FP_MAX', '1.5'))             # the strip ends where one picture row covers this many metres of track (128 m on the ride, 58 m on RailGoerl24)
N_REF, BASE_MIN, HIST = 5, 0.8, 60
NOISE, GRAD = 6.0, 2.0
LAT_BAND, LAT_MAX = 20, 8                                  # lateral registration: per 2 m of track, at most +-0.32 m
LEVEL, MIN_AREA, DECAY = float(os.environ.get('LEVEL', '2.0')), 0.15, 0.7
SIG = (0, 1, 2, 4, 8, 16, 32, 64)                          # along-track blur levels (cells)
G_SHIFT = int(os.environ.get('G_SHIFT', '4'))
CSTEP, HYP, N_RHO, BASE_U, LEVEL_U = 5, (0.4, 1.0, 1.8), 24, float(os.environ.get('BASE_U', '2.5')), float(os.environ.get('LEVEL_U', '1.0'))   # upright test: a foot every 0.5 m, heights tried, samples up the thing, least baseline (m), level
RIDE_G = dict(V_H=355.3, U_VP=670.3, F_PX=4655.0, F_FOOT=10994.0)
XS = (np.arange(NX) - NX / 2 + 0.5) * DX


def mask_of(stem):
    from common import DATA
    p = os.path.join(DATA, 'masks', 'band', 'rail', stem + '.png'); return (cv2.imread(p, 0) > 127) if os.path.exists(p) else None


def read(p):
    im = cv2.imread(p); return cv2.resize(im, (1280, 720)) if im.shape[1] != 1280 else im


def blur_rows(S, foot):
    """each row blurred along the track with sigma = 0.5 footprint (in cells), from a few fixed levels"""
    lv = np.clip(np.searchsorted(SIG, 0.5 * foot / DS), 0, len(SIG) - 1); out = S.copy()
    for k in np.unique(lv):
        if SIG[k] == 0: continue
        rows = np.nonzero(lv == k)[0]; a, b = max(0, rows[0] - 3 * SIG[k]), min(len(S), rows[-1] + 3 * SIG[k] + 1)
        out[rows] = cv2.GaussianBlur(S[a:b], (1, 0), sigmaX=0.01, sigmaY=SIG[k], borderType=cv2.BORDER_REPLICATE)[rows - a]
    return out


class Layer:
    def __init__(self, g):
        self.g = g; self.vh, self.uvp, self.F, self.FF = g['V_H'], g['U_VP'], g['F_PX'], g['F_FOOT']; self.cam = self.FF / self.F
        self.zmin = self.FF / (717.0 - self.vh); self.zmax = float(np.sqrt(FP_MAX * self.FF))
        self.hist = collections.deque(maxlen=HIST)          # (odo, i0, strip float32 (n, NX, 3), valid (n,))
        self.axis = None                                    # (s ascending, lateral of the axis from the optical axis in m) of the previous picture
        self.obj = {}                                       # object layer: sparse rows i -> evidence (NX,)
        self.O = None; self.o_last = None; self.prev = collections.deque(maxlen=3); self.ms = {}; self.up = {}; self.prev_u = collections.deque(maxlen=3)

    def set_axis(self, uc, odo):
        """uc: per picture row the track centre column (NaN where unknown) of a picture taken at odo -> the axis in track coordinates"""
        ok = np.isfinite(uc)
        if ok.sum() < 20: return
        v = np.arange(len(uc)); u = np.interp(v, v[ok], uc[ok]); v = v[v > self.vh + 2]; Z = self.FF / (v - self.vh); self.axis = ((odo + Z)[::-1].copy(), ((u[v] - self.uvp) * Z / self.F)[::-1].copy(), odo + Z[ok[v]].max())

    def rows(self, odo):
        return int(np.ceil((odo + self.zmin) / DS)), int(np.floor((odo + self.zmax) / DS))

    def bev(self, im, odo, dv=0.0, yaw=0.0):
        i0, i1 = self.rows(odo); s = np.arange(i0, i1) * DS; Z = s - odo; lat = np.interp(s, self.axis[0], self.axis[1]) + yaw * Z
        mx = (self.uvp + (lat[:, None] + XS[None, :]) * (self.F / Z)[:, None]).astype(np.float32); my = np.repeat((self.vh + dv + self.FF / Z)[:, None], NX, 1).astype(np.float32)
        return i0, cv2.remap(im, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0)).astype(np.float32), Z, (mx >= 0) & (mx <= im.shape[1] - 1)

    def expected(self, odo, i0, n):
        """median over earlier pictures from other places; (E, have, coarsest footprint per row)"""
        refs = []; last = odo
        for o, j0, S, ok in reversed(self.hist):
            if last - o < BASE_MIN: continue
            last = o; refs.append((o, j0, S, ok))
            if len(refs) == N_REF: break
        if not refs: return None, None, None
        st = np.full((len(refs), n, NX, 3), np.nan, np.float32); fp = np.zeros(n, np.float32)
        for k, (o, j0, S, ok) in enumerate(refs):
            a, b = max(i0, j0), min(i0 + n, j0 + len(S))
            if b <= a: continue
            x = S[a - j0:b - j0].copy(); x[~ok[a - j0:b - j0]] = np.nan; st[k, a - i0:b - i0] = x
            Z = np.arange(a, b) * DS - o; fp[a - i0:b - i0] = np.maximum(fp[a - i0:b - i0], Z * Z / self.FF)
        cnt = np.isfinite(st[..., 0]).sum(0)
        with np.errstate(all='ignore'): E = np.nanmedian(st, 0)
        return np.nan_to_num(E), cnt >= 1, fp

    def step(self, im, odo, uc_prev=None, odo_prev=None):
        """one picture -> dict(i0, S new strip, E expected, R residual (normalised), O object layer over the strip rows, regions)"""
        t0 = time.perf_counter()
        if uc_prev is not None: self.set_axis(uc_prev, odo_prev)
        if self.axis is None: return None
        i0, S, Z, ok = self.bev(im, odo); n = len(S); foot = Z * Z / self.FF; t1 = time.perf_counter()
        E, have, fp = self.expected(odo, i0, n); moved = self.o_last is None or abs(odo - self.o_last) >= 0.05; R = np.zeros((n, NX), np.float32); dv = yaw = 0.0
        if E is not None and have.any():
            f2 = np.maximum(fp, foot); Eb = blur_rows(E, f2); near = have & ok & (Z[:, None] < np.median(Z[have.any(1)])) if have.any() else have

            def resid(S_, ok_):
                Sb = blur_rows(S_, f2); d = np.abs(Sb - Eb).sum(2); m = have & ok_
                return Sb, d, m
            if moved:                                       # pitch (rows) from a small grid, then a lateral shift per stretch of track
                best = None
                for dv_ in (-1.5, -0.75, 0.0, 0.75, 1.5):
                    if dv_ == 0: S_, ok_ = S, ok
                    else: _, S_, _, ok_ = self.bev(im, odo, dv_, 0.0)
                    c = float(np.abs(S_[near & ok_] - E[near & ok_]).mean()) if (near & ok_).sum() > 500 else 1e9
                    if best is None or c < best[0] - (0.3 if dv_ != 0 else 0.0): best = (c, dv_, S_, ok_)
                _, dv, S, ok = best
            S, sh = self.lateral(S, E, have & ok)
            Sb, d, m = resid(S, ok)
            for a in range(0, n, 100):                      # gain per distance band (exposure, haze)
                q = m[a:a + 100]
                if q.sum() > 200:
                    gn = np.median(Sb[a:a + 100][q].sum(1)) / max(1.0, np.median(Eb[a:a + 100][q].sum(1))); d[a:a + 100] = np.abs(Sb[a:a + 100] - gn * Eb[a:a + 100]).sum(2)
            gx = np.maximum(np.abs(np.gradient(Eb.sum(2), axis=1)), np.abs(np.gradient(Sb.sum(2), axis=1))); gx = cv2.dilate(gx, np.ones((1, 7), np.uint8))
            R = np.where(m, d / (NOISE + GRAD * gx), 0).astype(np.float32); R = cv2.blur(R, (3, 3))
        t2 = time.perf_counter()
        # object layer in track coordinates
        if moved:
            for i in list(self.obj):
                self.obj[i] *= DECAY
                if i < i0 - 50: del self.obj[i]
        O = np.zeros((n, NX), np.float32)
        for k in range(n):                                  # evidence = running mean of the residual at this place of the line, over pictures from new places
            e = self.obj.get(i0 + k)
            if e is None:
                if moved and R[k].max() > 1: self.obj[i0 + k] = (1 - DECAY) * R[k]
            else:
                if moved: e += (1 - DECAY) * R[k]
                O[k] = e
        self._ref = next(((o, j0, S_, ok_) for o, j0, S_, ok_ in reversed(self.hist) if odo - o >= BASE_U), None)        # for the upright test: the newest earlier picture taken at least BASE_U m back
        if moved or not self.hist: self.hist.append((odo, i0, S, ok.copy()))
        else: self.hist[-1] = (odo, i0, S, ok.copy())       # standing: the newest picture replaces the last (no new place)
        self.o_last = odo
        reg = self.regions(O, R, i0, Z, odo); t3 = time.perf_counter(); U, reg_u = self.upright(S, ok, i0, Z, odo, moved); reg += reg_u; t4 = time.perf_counter()
        self.ms = dict(warp=1e3 * (t1 - t0), expected=1e3 * (t2 - t1), layer=1e3 * (t3 - t2), upright=1e3 * (t4 - t3))
        return dict(i0=i0, S=S, E=E, R=R, O=O, Z=Z, have=have, regions=reg, dv=dv, yaw=yaw, ok=ok, U=U)

    def lateral(self, S, E, m):
        """shift the new strip across the track, per stretch of LAT_BAND rows, to where its lateral gradient profile fits the expectation best"""
        n = len(S); gs = np.gradient(S.sum(2), axis=1); ge = np.gradient(E.sum(2), axis=1); nb = max(1, n // LAT_BAND); sh = np.zeros(nb)
        for b in range(nb):
            q = slice(b * LAT_BAND, (b + 1) * LAT_BAND if b < nb - 1 else n)
            if m[q].mean() < 0.5: continue
            a, e = gs[q].mean(0), ge[q].mean(0); best = None
            for d in range(-LAT_MAX, LAT_MAX + 1):
                c = float((a[max(0, -d):NX - max(0, d)] * e[max(0, d):NX - max(0, -d)]).sum()) - 1e-3 * abs(d)      # new column j shows what the expectation has at j + d
                if best is None or c > best[0]: best = (c, d)
            sh[b] = best[1]
        if nb >= 3: sh = np.array([np.median(sh[max(0, b - 1):b + 2]) for b in range(nb)])
        rows = np.clip(np.arange(n) // LAT_BAND, 0, nb - 1); out = S.copy()
        for d in np.unique(sh):
            if d == 0: continue
            q = sh[rows] == d; out[q] = np.roll(S[q], int(d), axis=1)
        return out, sh

    def upright(self, S, ok, i0, Z, odo, moved):
        """Height test per foot place (every CSTEP rows) and column: does the stretch beyond the foot look like the EARLIER picture's ground
        at the same track cells (flat: rail, ballast, a cover), or like the earlier picture's stretch at the same HEIGHT above the foot
        (upright: rho = ground distance / foot distance is the same in both pictures for a point of the thing)? Score = mean |new - earlier,
        ground| - mean |new - earlier, upright| over N_RHO samples up to the height tried, /NOISE; > 0 = stands up. Kept as a running mean
        per place of the line. -> (score map of this picture (places x columns) or None, steady regions)"""
        ref = self._ref; n = len(S); U = None
        if ref is not None and moved:
            o_r, j0, Sr, okr = ref; Sb = blur_rows(S, Z * Z / self.FF); Zr = (j0 + np.arange(len(Sr))) * DS - o_r; Rb = blur_rows(Sr, Zr * Zr / self.FF)
            m = ok[:min(n, 200)] & True; g = np.median(Sb[:min(n, 200)][m].sum(1)) / max(1.0, np.median(Rb[:200][okr[:200]].sum(1))) if m.sum() > 500 and okr[:200].sum() > 500 else 1.0; Rb = Rb * g
            k0 = (-i0) % CSTEP; cand = np.arange(k0, n - 3, CSTEP); U = np.full((len(cand), NX), np.nan, np.float32); Hh = np.zeros((len(cand), NX), np.float32)
            for a, kc in enumerate(cand):
                Z0 = Z[kc]; Z0r = Z0 + (odo - o_r); best = None
                for h in HYP:
                    rho = np.linspace(1.0, self.cam / (self.cam - h), N_RHO + 1)[1:]; k = np.rint(kc + (rho - 1) * Z0 / DS).astype(int); kg = k + i0 - j0; ku = np.rint(((o_r + rho * Z0r) / DS) - j0).astype(int)
                    v = (k < n) & (kg >= G_SHIFT) & (kg < len(Sr) - G_SHIFT) & (ku < len(Sr)); v[1:] &= k[1:] != k[:-1]
                    if v.sum() < 4: continue
                    k, kg, ku = k[v], kg[v], ku[v]; mk = (ok[k] & okr[kg] & okr[ku]).mean(0) > 0.8
                    dg = np.min([cv2.blur(np.abs(Sb[k] - Rb[kg + d_]).sum(2).mean(0)[None], (5, 1))[0] for d_ in range(-G_SHIFT, G_SHIFT + 1, 2)], 0)      # the ground may sit a few cells off along the track (odometer, pitch): its best fit counts
                    sc = (dg - cv2.blur(np.abs(Sb[k] - Rb[ku]).sum(2).mean(0)[None], (5, 1))[0]) / NOISE; sc = np.where(mk, sc, np.nan)
                    if best is None: best = sc; Hh[a] = h
                    else: q = np.nan_to_num(sc, nan=-9) > np.nan_to_num(best, nan=-9); best = np.where(q, sc, best); Hh[a][q] = h
                if best is not None: U[a] = best
            for a, kc in enumerate(cand):
                ci = (i0 + kc) // CSTEP; e = self.up.get(ci); u = np.nan_to_num(U[a])
                if e is None: self.up[ci] = [(1 - DECAY) * u, Hh[a].copy()]
                else: e[0] *= DECAY; e[0] += (1 - DECAY) * u; e[1] = np.where(u > 0.5 * LEVEL_U, Hh[a], e[1])
            for ci in [c for c in self.up if c < i0 // CSTEP - 20]: del self.up[ci]
        c0, c1 = -(-i0 // CSTEP), (i0 + n) // CSTEP; E = np.zeros((max(0, c1 - c0), NX), np.float32); HH = np.zeros_like(E)
        for ci in range(c0, c1):
            e = self.up.get(ci)
            if e is not None: E[ci - c0], HH[ci - c0] = e
        out = []
        if E.size:
            nl, lab, st, _ = cv2.connectedComponentsWithStats((E > LEVEL_U).astype(np.uint8), connectivity=8)
            for k in range(1, nl):
                j0_, r0, w, h_, area = st[k]
                if area < 4 or w < 3: continue
                hh = float(np.median(HH[lab == k])); s0 = (c0 + r0) * CSTEP * DS; z0 = s0 - odo
                out.append(dict(kind='upright', s0=float(s0), s1=float(s0 + h_ * CSTEP * DS), x0=float(XS[j0_] - DX / 2), x1=float(XS[min(NX - 1, j0_ + w - 1)] + DX / 2), area=float(area * CSTEP * DS * DX), peak=float(E[lab == k].max()), now=0.0, height=hh))
        for r in out: r['steady'] = sum(any(q['s0'] < r['s1'] + 1 and r['s0'] < q['s1'] + 1 and q['x0'] < r['x1'] and r['x0'] < q['x1'] for q in p) for p in self.prev_u) >= 2
        if moved: self.prev_u.append(out)
        return U, out

    def regions(self, O, R, i0, Z, odo):
        hot = (O > LEVEL).astype(np.uint8); hot = cv2.morphologyEx(hot, cv2.MORPH_CLOSE, np.ones((9, 3), np.uint8)); n, lab, st, _ = cv2.connectedComponentsWithStats(hot, connectivity=8); out = []
        for k in range(1, n):
            j0, r0, w, h, area = st[k]
            if area * DS * DX < MIN_AREA: continue
            out.append(dict(kind='residual', s0=float((i0 + r0) * DS), s1=float((i0 + r0 + h) * DS), x0=float(XS[j0] - DX / 2), x1=float(XS[min(NX - 1, j0 + w - 1)] + DX / 2), area=float(area * DS * DX), peak=float(O[lab == k].max()), now=float(R[lab == k].mean())))
        for r in out: r['steady'] = sum(any(q['s0'] < r['s1'] and r['s0'] < q['s1'] and q['x0'] < r['x1'] and r['x0'] < q['x1'] for q in p) for p in self.prev) >= 2
        self.prev.append(out); return out


def panel(d, zs=(), h=600, regions=()):
    """expected | new | residual | object layer, far at the top; resized to h rows"""
    S, E, R, O = d['S'], d['E'] if d['E'] is not None else np.zeros_like(d['S']), d['R'], d['O']; hm = lambda x: cv2.applyColorMap(np.clip(x / (2 * LEVEL) * 255, 0, 255).astype(np.uint8), cv2.COLORMAP_INFERNO)
    U = d.get('U'); Uc = np.zeros_like(S, dtype=np.uint8) if U is None else cv2.applyColorMap(np.clip(127 + 127 * np.nan_to_num(cv2.resize(U, (NX, len(S)), interpolation=cv2.INTER_NEAREST)) / (2 * LEVEL_U), 0, 255).astype(np.uint8), cv2.COLORMAP_TWILIGHT_SHIFTED)
    t = np.concatenate([np.clip(E, 0, 255).astype(np.uint8), np.clip(S, 0, 255).astype(np.uint8), hm(R), hm(O), Uc], 1)[::-1]
    t = cv2.resize(t, (5 * NX, h), interpolation=cv2.INTER_AREA); y_of = lambda z: int(h * (1 - (z - d['Z'][0]) / (d['Z'][-1] - d['Z'][0])))
    for k, name in enumerate(('expected', 'new strip', 'residual', 'object layer', 'upright score')): cv2.putText(t, name, (k * NX + 3, h - 6), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 255), 1, cv2.LINE_AA)
    for r in regions:                                       # steady regions of the object layer, drawn on the new strip
        cv2.ellipse(t, (NX + int((0.5 * (r['x0'] + r['x1']) + HALF) / DX), (y_of(r['z0']) + y_of(r['z1'])) // 2), (int(0.5 * (r['x1'] - r['x0']) / DX) + 4, abs(y_of(r['z0']) - y_of(r['z1'])) // 2 + 4), 0, 0, 360, (0, 0, 255) if r['kind'] == 'residual' else (0, 255, 255), 1, cv2.LINE_AA)
    for z in zs:
        y = y_of(z)
        if 0 <= y < h: cv2.line(t, (0, y), (10, y), (0, 255, 0), 2); cv2.line(t, (NX, y), (NX + 10, y), (0, 255, 0), 2)
    return t


EXTRA = {'ride': [dict(name='motor_cover', cls='cover', s=1031.0)]}        # RESULTS.md: the cover of the ride's switch 2 lies at 1031 m
tol = lambda z: max(1.5, 0.15 * z)


def things_of(pk, pn, f):
    out = []
    for o in list(pk['objects']) + EXTRA.get(pn, []):
        if o.get('frames') and not o['frames'][0] <= f['i'] <= o['frames'][1]: continue
        z = o['z'].get(str(f['i'])) if 'z' in o else o['s'] - f['odo']
        if z is not None and z > 3: out.append((o['name'], float(z)))
    return out


def play(pn, start=0, last=10 ** 9, want=()):
    """one recording from picture `start` (the layer starts empty there) -> per picture dict(i, odo, regions, things, ms), panels of the wanted pictures"""
    from common import package
    from variants import region as RG
    pk = package(pn); g = pk.get('geometry') or RIDE_G; L = Layer(g); out = []; ucp = op = None; pan = {}
    for f in pk['frames']:
        if f['i'] < start or f['i'] > last: continue
        stem = f.get('stem') or os.path.splitext(os.path.basename(f['img']))[0]; m = mask_of(stem)
        if not os.path.exists(f['img']): continue
        d = L.step(read(f['img']), f['odo'], ucp, op)
        if m is not None: ucp, op = RG.centre_line(m, g['V_H'], g['U_VP'], g['F_PX'] / g['F_FOOT']), f['odo']
        if d is None: continue
        for r in d['regions']: r['z0'], r['z1'] = r['s0'] - f['odo'], r['s1'] - f['odo']; r['h'] = r.get('height', L.cam * (1 - max(r['z0'], 1.0) / max(r['z1'], 1.0)))       # residual: the height that would smear from the near to the far end; upright: the height tried that fits best
        th = things_of(pk, pn, f); out.append(dict(i=f['i'], odo=f['odo'], regions=d['regions'], things=th, ms=dict(L.ms), zr=(float(d['Z'][0]), float(d['Z'][-1])), have=float(d['have'].mean()) if d['have'] is not None else 0.0))
        if f['i'] in want:
            t = panel(d, [z for _, z in th], regions=[r for r in d['regions'] if r['steady'] and (r['kind'] != 'upright' or r['peak'] >= float(os.environ.get('PK', '5')))]); cv2.putText(t, f"{pn} {f['i']}  {d['Z'][0]:.0f}-{d['Z'][-1]:.0f} m  " + ' '.join(f'{n[-12:]} {z:.0f} m' for n, z in th if d['Z'][0] <= z <= d['Z'][-1]), (2, 12), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 255), 1); pan[f['i']] = t
    return dict(pn=pn, start=start, f_px=g['F_PX'], frames=out), pan


def on_thing(r, zt): return r['z0'] - tol(zt) <= zt <= r['z0'] + tol(zt) + (0.5 * (r['z1'] - r['z0']) if r['kind'] == 'residual' else r['z1'] - r['z0'])


if __name__ == '__main__':
    from common import package, load, save, HERE
    from variants.naming import sbin
    od = sys.argv[1]; os.makedirs(od, exist_ok=True)
    if sys.argv[2] == '--table':
        PK = float(os.environ.get('PK', '0')); SL = load(os.path.join(HERE, 'switch_labels.json')); RUNS = [load(p) for p in sorted(glob.glob(os.path.join(od, 'layer9_*.json')))]; first = {}
        for R in RUNS:
            for fr in R['frames']:
                for name, _ in fr['things']: first[name] = min(first.get(name, 10 ** 9), fr['i'])
        for KIND in ('upright', 'residual', 'any'):
            found = collections.defaultdict(lambda: collections.defaultdict(lambda: [0, 0, []])); false = collections.Counter(); ms = collections.defaultdict(list)
            for R in RUNS:
                pn, start = R['pn'], R['start']; kind_of = lambda i: next((k for a, b, k in SL.get(pn, {}).get('frames', []) if a <= i <= b), 'ride' if pn == 'ride' else 'unlabelled'); recent = collections.deque(maxlen=15)
                for fr in R['frames']:
                    st = [r for r in fr['regions'] if r['steady'] and KIND in ('any', r['kind']) and (r['kind'] != 'upright' or r['peak'] >= PK)]; recent.append([fr['odo'] + z for _, z in fr['things']])
                    for name, zt in fr['things']:
                        if not fr['zr'][0] <= zt <= fr['zr'][1]: continue
                        if pn != 'ride' and start not in (0, first[name]): continue           # a thing is read from the run that starts at its own first picture (no memory of the clear track), and from the whole run
                        c = found[f"{name}{' (+ memory of the clear track)' if start == 0 and pn != 'ride' and first[name] > 0 else ''}"][sbin(R['f_px'] / zt)]; hit = [r for r in st if on_thing(r, zt)]; c[0] += 1; c[1] += bool(hit)
                        if hit: c[2].append(max(r['h'] for r in hit))
                    if start: continue                                                       # false regions and time: the runs from the first picture
                    for k, v in fr['ms'].items(): ms[k].append(v)
                    kd = kind_of(fr['i']); false[(kd, 'pictures')] += 1
                    for r in st:
                        if not any(abs(fr['odo'] + r['z0'] - s_) <= 2 * tol(r['z0']) + (r['z1'] - r['z0']) for q in recent for s_ in q): false[(kd, sbin(R['f_px'] / max(r['z0'], 1.0)))] += 1
            print(f'\n== track layer, {KIND} regions (LEVEL {LEVEL}, LEVEL_U {LEVEL_U}): pictures with a steady region at the thing / pictures in which it is inside the strip, by px per metre; [median height, m]')
            print(f"{'thing':52s}" + ''.join(x.rjust(16) for x in ('20-40', '40-80', '80+')))
            for t, d in sorted(found.items()): print(f'{t:52s}' + ''.join(((f'{d[b][1]}/{d[b][0]}' + (f' [{np.median(d[b][2]):.2f}]' if d[b][2] else '')) if d[b][0] else '-').rjust(16) for b in (3, 4, 5)))
            print('false steady regions per 100 pictures, by kind of track (pictures) and size bin 20-40 / 40-80 / 80+:')
            for kd in sorted(set(k[0] for k in false)): n = false[(kd, 'pictures')]; print(f'   {kd:11s} ({n:4d})  ' + ' / '.join(f'{100 * false[(kd, b)] / max(1, n):.1f}' for b in (3, 4, 5)))
        print('ms per picture (median / p95): ' + ', '.join(f'{k} {np.median(v):.1f} / {np.percentile(v, 95):.1f}' for k, v in ms.items()))
    elif sys.argv[2] == '--picture':                        # python layer9.py OUT --picture OUT.jpg PACKAGE:START:PICTURE,PICTURE ...
        tiles = []
        for a in sys.argv[4:]:
            pn, start, w = a.split(':'); w = [int(x) for x in w.split(',')]; _, pan = play(pn, int(start), max(w), w); tiles += [pan[i] for i in w if i in pan]
        cv2.imwrite(sys.argv[3], np.concatenate(tiles, 1), [cv2.IMWRITE_JPEG_QUALITY, 88])
    else:                                                   # python layer9.py OUT PACKAGE[:START] ...
        for a in sys.argv[2:]:
            pn, start = (a.split(':') + ['0'])[:2]; R, _ = play(pn, int(start)); save(os.path.join(od, f'layer9_{pn}_{start}.json'), R); print(pn, start, len(R['frames']), 'pictures', flush=True)
