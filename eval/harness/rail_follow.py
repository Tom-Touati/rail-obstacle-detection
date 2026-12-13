"""Switch test (user's idea, 13 Dec 2026): follow the RAIL LINES of our track from the bottom of the picture upward, assuming they continue.
Per picture: grey picture and the whole-frame Mask2Former rail-track mask are resampled into the strip of our track (rows = range ahead from the
nearest visible row upward, columns = metres across from our band's centre; rails39.Mosaic). Rail-likeness = ridge across the track (rails39.ridge),
kept only on / next to the mask. Lines:
  - our two rails are SEEDED in the nearest rows (the two strongest ridges one gauge apart around the band centre) and FOLLOWED row by row:
    the next position is predicted from the recent direction (slope EMA), the best ridge in a small window is taken, and through gaps the line
    coasts on its direction (it is assumed to continue);
  - every other ridge inside the corridor starts a line; a line that appears next to one of ours (0.12-0.5 m) is a BRANCH (split point recorded),
    a line that runs into one of ours ends there (merge point recorded); both are followed the same way.
Wideness: per row the distance between our followed rails; its median over the far half of the strip is the picture's gauge scale (the gauge
"seen from the top"); offsets of other lines are rescaled by it. A switch = a branch / merging line that leaves our rail at 1:5-1:80
(rails39.switch_rails); START = the split / merge point (blade tips), END = where the outermost connected line is D_END + one gauge outside our rail.
Through the video: per-picture spans are looks in line coordinates (odometer + range), grouped as in rails39.RailSpans (>= N_LOOKS looks).
python rail_follow.py OUT_DIR PACKAGE...   (env: R_NG, R_NL, F_WIN, F_GAP) -> OUT_DIR/h_<package>.json as run39 writes (scored by score39.py)
Never reads evaluate.py."""
import json, os, sys, time
import cv2
import numpy as np
os.environ.setdefault('R_ZMAX', '300')             # the strip reaches 300 m (rails39 reads it at import; R: our rails are followed to 200-300 m on the tuning recordings)
import rails39 as R

DS, DX, HALF, GAUGE = R.DS, R.DX, R.HALF, R.GAUGE
WIN = float(os.environ.get('F_WIN', '2.5'))       # cells a followed line may move from its prediction per row (R: 1 in 5 = 1.7 cells per 0.25 m row + noise)
GAP_OTH = 1.5                                     # m other lines may be lost (as rails39.GAPR)
ARC = int(os.environ.get('F_ARC', '1'))           # 1: END from an arc fitted to the outermost switch rail (d = s^2 / 2R) instead of its straight far part
OUT_MIN = float(os.environ.get('F_OUT', '0.6'))   # m outside our track the outermost switch rail must reach (set on the tuning recordings: 0.3 gave 2 false spans on x_rg55, 0.6 none and lost ride A, whose other track is not laid)
SPLIT = (0.12, 0.5)                               # m from one of our rails where a new ridge is a branch of it (R: two rail heads apart .. a third of the gauge)
MASKW = 0.25                                      # m: a ridge counts if the rail-track mask is within this distance across (R: the mask's edge cuts rail heads)
POL_M = 25.0                                      # m of the nearest rows that decide the rails' polarity (R: a rail is a bright head or a dark line; its flanks give the opposite peaks)
REACQ = float(os.environ.get('F_REACQ', '0.15'))  # cells per lost row the search window of a main rail widens (R: gated by the gauge to the other rail)
DP_B = 4; DP_STEP = 3; LAM = float(os.environ.get('F_LAM', '0.1'))   # rows per block (1 m), cells a block may move (1 in 11), cost per cell^2 (R: rail score per block is 0-2)
MODE = os.environ.get('F_MODE', 'dp')
POL = os.environ.get('F_POL', '1')                # rail polarity: 1 = bright rail heads (default; R: on the ride and the external tuning recordings the far rails are bright lines), auto = chosen per picture
G_FAR = (30.0, 100.0)                             # m past the nearest row where the gauge is chosen (R: rails are single 1-3 px lines there)
G_HIST = []                                       # gauges (cells) chosen on the far band in earlier pictures of this recording (causal); after 10 pictures their median +-2 cells is searched
SUP = 0.35                                        # ridge score (share of our rails' level) at the path that counts as the rail seen in that row
SEED_M = 3.0                                      # m of the nearest rows that seed our rails
FIT_M = float(os.environ.get('F_FIT', '15'))      # m of accepted points the curve of a main rail is fitted to (R: a curve of R 300 m bends 0.4 m in 15 m)
KMAX = DS * DS / 1500.0 / DX                      # cells per row^2: curvature left in the strip (R: the strip already follows our band's axis; residual radius >= 1500 m)
GTOL = float(os.environ.get('F_GTOL', '0.10'))    # m the gauge between the two main rails may differ from its running value (R: 0.07 m rail head + noise)


def smooth_prof(prof):
    """our band's centre per row, smoothed along the range: local linear fit in image columns over +-max(6 m, 12 % of range), robust (two passes,
    rows off by > 6 px dropped). The band log's centre jitters by several pixels at short range; the strip must follow the track, not the jitter."""
    p = [r for r in prof if len(r) >= 7]
    if len(p) < 10: return prof
    z = np.array([r[0] for r in p]); c = np.array([r[-1] for r in p], float); cs = c.copy(); keep = np.ones(len(z), bool)
    for _ in range(2):
        for j in range(len(z)):
            w = max(6.0, 0.12 * z[j]); k = keep & (np.abs(z - z[j]) <= w)
            if k.sum() >= 3: a = np.polyfit(z[k] - z[j], c[k], 1); cs[j] = a[-1]
        keep = np.abs(c - cs) <= 6.0
    return [list(r[:-1]) + [float(v)] for r, v in zip(p, cs)]


def strip_of(img, vh, prof, odo, g, ZMAX=R.ZMAX):
    """the picture's strip (rows from near to far): image resampled with rails39.Mosaic; returns (i0, W, mx, my) with the remap grids"""
    prof = smooth_prof(prof)
    M = R.Mosaic(g, int((odo + ZMAX) / DS) + 8); r = M.add(img, vh, prof, odo)
    if r is None: return None
    i0, W = r; zz = (i0 + np.arange(len(W))) * DS - odo
    p = [(q[0], q[-1]) for q in prof if len(q) >= 7]; z = np.array([a for a, _ in p]); c = np.array([b for _, b in p])
    cc = np.interp(zz, z[::-1], c[::-1]); s = g['F_PX'] / zz
    mx = (cc[:, None] + R.XS[None, :] * s[:, None]).astype(np.float32); my = np.repeat((vh + g['F_TIMES_H'] / zz)[:, None], R.NX, 1).astype(np.float32)
    return i0, W, mx, my


def peaks_rows(Rr, thr):
    pk = (Rr >= np.roll(Rr, 1, 1)) & (Rr > np.roll(Rr, -1, 1)) & (Rr >= np.roll(Rr, 2, 1)) & (Rr >= np.roll(Rr, -2, 1)) & (Rr > thr); pk[:, :3] = False; pk[:, -3:] = False
    out = []; vals = peaks_rows.vals = []
    for i in range(len(Rr)):
        xs = np.nonzero(pk[i])[0]; sub = []
        for x in xs:
            y0, y1, y2 = Rr[i, x - 1], Rr[i, x], Rr[i, x + 1]; d = y0 - 2 * y1 + y2; sub.append(x + (0.5 * (y0 - y2) / d if d < 0 else 0.0))
        out.append(np.array(sub)); vals.append(Rr[i, xs] if len(xs) else np.zeros(0))
    return out


def dp_path(S, G, x0l, nb):
    """best pair path (left rail column per block) for gauge G cells on block scores S; returns (score per block, path)"""
    NXc = S.shape[1]; steps = range(-DP_STEP, DP_STEP + 1)
    Pp = np.full((nb, NXc), -1e3, np.float32); Pp[:, :NXc - G] = S[:, :NXc - G] + S[:, G:]
    D = Pp[0] - 0.02 * np.abs(np.arange(NXc) - x0l); arg = np.zeros((nb, NXc), np.int16)
    for b in range(1, nb):
        cands = np.stack([np.roll(D, d) - LAM * d * d for d in steps]); cands[:, :DP_STEP] = -1e9; cands[:, -DP_STEP:] = -1e9
        j = cands.argmax(0); D = Pp[b] + cands[j, np.arange(NXc)]; arg[b] = np.array(steps)[j]
    path = np.zeros(nb, int); path[-1] = int(D.argmax())
    for b in range(nb - 1, 0, -1): path[b - 1] = path[b] - arg[b, path[b]]
    return float(D.max()) / nb, path


def far_score(Rn, n):
    B = DP_B; nb = max(1, n // B); b0, b1 = int(G_FAR[0] / (DS * B)), min(nb, int(G_FAR[1] / (DS * B)))
    if b1 - b0 < 10: b0, b1 = 0, nb
    S = np.stack([Rn[b * B:(b + 1) * B].max(0) for b in range(b0, b1)])
    Gs = range(int(0.8 * GAUGE / DX), int(1.25 * GAUGE / DX) + 1, 2) if len(G_HIST) < 10 else [int(round(np.median(G_HIST[-50:])))]
    return max(dp_path(S, G, Rn.shape[1] // 2 - G // 2, b1 - b0)[0] for G in Gs)


def own_dp(Rn, x0l, x0r, n):
    """our two rails as ONE pair path through the strip, from the bottom up: dynamic programming over blocks of B rows on the summed ridge score
    of the left rail at x and the right one at x + G. G = the gauge in cells, constant in the strip; it is chosen on the FAR band (G_FAR m past
    the nearest row: each rail is one thin line there, while at short range a rail head's two edges and its shadow give parallel ridges), i.e.
    the gauge 'seen from the top', and then holds for the whole path. Moves between blocks cost LAM per cell^2; gaps get no score, so the path
    is carried straight through them."""
    B = DP_B; nb = max(1, n // B); S = np.zeros((nb, Rn.shape[1]), np.float32)
    for b in range(nb): S[b] = Rn[b * B:(b + 1) * B].max(0)
    if len(G_HIST) >= 10: gm = int(round(np.median(G_HIST[-50:]))); Gs = range(gm - 2, gm + 3)            # the recording's gauge in the strip, from earlier pictures
    else: Gs = range(int(0.8 * GAUGE / DX), int(1.25 * GAUGE / DX) + 1)                      # first pictures: every plausible gauge (strip scale 0.8-1.25)
    b0, b1 = int(G_FAR[0] / (DS * B)), min(nb, int(G_FAR[1] / (DS * B)))
    if b1 - b0 >= 10: G = max(Gs, key=lambda G: dp_path(S[b0:b1], G, x0l, b1 - b0)[0])
    else: G = max(Gs, key=lambda G: dp_path(S, G, x0l, nb)[0])
    own_dp.G_far = G
    sc, path = dp_path(S, G, x0l, nb); own_dp.last_score = sc
    rows = np.arange(n); bc = np.arange(nb) * B + 0.5 * (B - 1); xl = np.interp(rows, bc, path.astype(float)); xr = xl + G
    return xl, xr, G

def follow(W, Wm):
    """lines of one strip: own rails xl, xr (per row, coasting through gaps) and the other lines [(rows, xs m, sg=1, kind, link_row)]"""
    r = R.ridge(W); n = len(W); c0 = int((HALF - GAUGE / 2) / DX); c1 = int((HALF + GAUGE / 2) / DX); h = int(0.3 / DX); ns = max(4, int(SEED_M / DS))
    near = cv2.dilate((Wm > 127).astype(np.uint8), np.ones((1, 2 * int(MASKW / DX) + 1), np.uint8)) > 0
    cor = np.abs(R.XS) <= 1.2; k = int(10 / DS)
    def level(Rr):                                                                           # rail level per row: running median (+-10 m) of the strongest ridge near the middle
        own0 = np.where(near[:, cor], Rr[:, cor], 0).max(1)
        lv = np.array([np.median(own0[max(0, i - k):i + k + 1]) for i in range(0, n, 8)]); return np.maximum(np.interp(np.arange(n), np.arange(0, n, 8), lv), 1e-3)
    best = None                                                                              # polarity (bright rail head or dark rail line): the one whose best
    for pol in ((1.0, -1.0) if POL == 'auto' else (float(POL),)):                            # pair path in the far band scores higher, on a common scale
        Rr_ = pol * r; sc = far_score(np.clip(np.where(near, Rr_, 0) / (np.percentile(np.abs(r[:, cor]), 99) + 1e-6), 0, 2).astype(np.float32), n)
        if best is None or sc > best[0]: best = (sc, pol)
    Rr = best[1] * r; follow.pol = best[1]
    own0 = np.maximum(Rr[:, c0 - h:c0 + h].max(1), Rr[:, c1 - h:c1 + h].max(1))           # rail level per row: running median (+-10 m) of the ridge at the nominal rails
    lvl = np.array([np.median(own0[max(0, i - k):i + k + 1]) for i in range(0, n, 8)]); lvl = np.maximum(np.interp(np.arange(n), np.arange(0, n, 8), lvl), 1e-3)
    P = peaks_rows(np.where(near, Rr, 0.0), R.T_REL * lvl[:, None])
    # seeds: per near row the pair of peaks one gauge apart nearest the centre; median of the first SEED_M m
    PV = peaks_rows.vals; sl, sr = [], []
    for i in range(ns):
        xs = (P[i] + 0.5) * DX - HALF; vs = PV[i]; bb = None
        for a, va in zip(xs, vs):
            for b, vb in zip(xs, vs):
                if 1.2 <= b - a <= 1.75 and abs(0.5 * (a + b)) <= 1.0:
                    sc = min(va, vb) - 0.2 * lvl[i] * abs(0.5 * (a + b))
                    if bb is None or sc > bb[0]: bb = (sc, a, b)
        if bb: sl.append(bb[1]); sr.append(bb[2])
    if len(sl) >= 2:                                                                         # the pair seen most consistently: median, then the rows near it
        ml, mr = np.median(sl), np.median(sr); k2 = [(a, b) for a, b in zip(sl, sr) if abs(a - ml) < 0.08 and abs(b - mr) < 0.08]
        if len(k2) >= 2: sl, sr = [a for a, _ in k2], [b for _, b in k2]
    if len(sl) < 1: sl, sr = [-GAUGE / 2], [GAUGE / 2]                                       # no clear pair: start on the band's nominal rails
    tr = [dict(kind='L', i=[0], x=[(np.median(sl) + HALF) / DX - 0.5], m=0.0, last=0, link=None),
          dict(kind='R', i=[0], x=[(np.median(sr) + HALF) / DX - 0.5], m=0.0, last=0, link=None)]
    for t in tr:                                                                             # snap each seed to the strongest peak within 0.15 m in the seed rows
        best = None
        for i2 in range(ns):
            for x, v in zip(P[i2], PV[i2]):
                if abs(x - t['x'][0]) <= 5 and (best is None or v > best[0]): best = (v, x)
        if best: t['x'][0] = best[1]
    done = []; own = {'L': np.full(n, np.nan), 'R': np.full(n, np.nan)}; gauge_run = None; nboth = 0
    if MODE == 'dp':
        Rn = np.clip(np.where(near, Rr, 0.0) / lvl[:, None], 0, 2).astype(np.float32); dl_, dr_, Gc = own_dp(Rn, tr[0]['x'][0], tr[1]['x'][0], n)
        sup = {'L': np.zeros(n, bool), 'R': np.zeros(n, bool)}; Ra = np.abs(r) / lvl[:, None]   # support: a ridge of either polarity at the path (a rail is a bright head or a dark line)
        for kk, base in (('L', dl_), ('R', dr_)):                                            # per row: the strongest ridge within 2 cells of the path, else the path
            for i in range(n):
                xs_ = P[i]; vs_ = PV[i]; c = np.abs(xs_ - base[i]) <= 2.0 if len(xs_) else np.zeros(0, bool)
                if c.any(): j = np.argmax(np.where(c, vs_, -1e9)); own[kk][i] = xs_[j]
                else: own[kk][i] = base[i]
                b0 = int(round(base[i])); sup[kk][i] = Ra[i, max(0, b0 - 2):b0 + 3].max() >= SUP if 0 <= b0 < Rn.shape[1] else False
            k3 = int(3 / DS); d = own[kk] - base                                             # the refinement is smoothed along the rail (median over 3 m): no per-row jumps
            own[kk] = base + np.array([np.median(d[max(0, i - k3):i + k3 + 1]) for i in range(n)])
        follow.sup = sup; follow.dbg = (follow.pol, Gc)
    if MODE != 'dp': own['L'][0], own['R'][0] = tr[0]['x'][0], tr[1]['x'][0]
    for i in range(1, n):
        xs = P[i]; used = np.zeros(len(xs), bool); act = [t for t in tr if t.get('end') is None]
        # our two rails: predict from the curve fitted to the last FIT_M m of accepted points (position, angle, curvature) and extrapolate it
        # across gaps; a ridge is accepted only on that curve (window grows slowly with the gap) and only if the gauge to the other rail holds
        pred = {}; cand = {}
        if MODE == 'dp':
            for kk in 'LR':
                if len(xs): used |= np.abs(xs - own[kk][i]) <= SPLIT[0] / DX     # a main rail's own flanks are not other lines
        for t in (tr[:2] if MODE != 'dp' else []):
            ii = np.array(t['i'], float); xx = np.array(t['x']); k = ii >= ii[-1] - FIT_M / DS
            if k.sum() >= 12:
                c = np.polyfit(ii[k] - i, xx[k], 2 if (ii[k][-1] - ii[k][0]) * DS > 8 else 1)
                if len(c) == 3 and abs(c[0]) > KMAX:                                         # curvature beyond a real track's: refit with it clipped
                    c0 = float(np.clip(c[0], -KMAX, KMAX)); c = np.r_[c0, np.polyfit(ii[k] - i, xx[k] - c0 * (ii[k] - i) ** 2, 1)]
                p = float(c[-1])
                slope = float(c[-2]) if len(c) > 1 else 0.0
            else:
                p = t['x'][-1] + t['m'] * (i - t['last']); slope = t['m']
            g = i - t['last']; bd = WIN + REACQ * min(g - 1, 40); pred[t['kind']] = (p, slope)
            best = None; vs = PV[i]
            for q, x in enumerate(xs):
                if abs(x - p) <= bd:
                    sc = vs[q] * (1 - 0.5 * ((x - p) / bd) ** 2)
                    if best is None or sc > best[2]: best = (abs(x - p), q, sc)
            cand[t['kind']] = best
        if MODE == 'dp': cand = {'L': None, 'R': None}
        if cand['L'] and cand['R'] and cand['L'][1] == cand['R'][1]: cand['L' if cand['L'][0] > cand['R'][0] else 'R'] = None
        if gauge_run is not None and nboth >= 8:                                             # gauge consistency: each accepted point against the other rail's position
            for kk, oo in (('L', 'R'), ('R', 'L')):
                if cand[kk]:
                    xo = xs[cand[oo][1]] if cand[oo] else pred[oo][0]; gg = (xs[cand[kk][1]] - xo) * (1 if kk == 'R' else -1)
                    if abs(gg - gauge_run) > GTOL / DX: cand[kk] = None
        for t in (tr[:2] if MODE != 'dp' else []):
            kk = t['kind']; p, slope = pred[kk]
            if cand[kk]:
                q = cand[kk][1]; used[q] = True; g = i - t['last']
                t['m'] = 0.8 * t['m'] + 0.2 * (xs[q] - t['x'][-1]) / g if len(t['i']) > 3 else (xs[q] - t['x'][-1]) / g
                t['i'].append(i); t['x'].append(xs[q]); t['last'] = i; own[kk][i] = xs[q]
            else:
                own[kk][i] = p                                                               # coast on the fitted curve (assumed to continue)
        if cand['L'] and cand['R']:                                                          # running gauge from rows where both rails were found (after 8 such rows it gates)
            gg = own['R'][i] - own['L'][i]; nboth += 1; g_acc = gg if nboth == 1 else (0.95 * g_acc + 0.05 * gg if nboth > 8 else g_acc + (gg - g_acc) / nboth)
            if nboth >= 8: gauge_run = g_acc
        for t in sorted(act[2:] if act[:2] == tr[:2] else [t for t in act if t['kind'] not in 'LR'], key=lambda t: -len(t['i'])):
            g = i - t['last']; p = t['x'][-1] + t['m'] * g; bd = WIN + 0.3 * (g - 1); j = None
            for q, x in enumerate(xs):
                if not used[q] and abs(x - p) <= bd: bd = abs(x - p); j = q
            if j is not None:
                used[j] = True; d = (xs[j] - t['x'][-1]) / g
                t['m'] = (0.8 * t['m'] + 0.2 * d) if len(t['i']) > 3 else 0.5 * t['m'] + 0.5 * d
                t['i'].append(i); t['x'].append(xs[j]); t['last'] = i
        if MODE != 'dp': own['L'][0], own['R'][0] = tr[0]['x'][0], tr[1]['x'][0]
        for t in act:                                                                        # ends: lost too long, or merged into one of ours
            if t['kind'] in 'LR': continue
            if (i - t['last']) * DS > GAP_OTH: t['end'] = 'lost'
            else:
                for kk in 'LR':
                    if abs(t['x'][-1] - own[kk][i]) < SPLIT[0] / DX and t['last'] == i: t['end'] = 'merge'; t['link_end'] = i; t['to'] = kk
        for q, x in enumerate(xs):                                                           # new lines: next to one of ours = branch, else free
            if used[q]: continue
            if any(abs(x - t2['x'][-1]) <= 2 for t2 in tr if t2.get('end') is None and t2['kind'] not in 'LR'): continue
            dl = min(abs(x - own['L'][i]), abs(x - own['R'][i])) * DX
            if dl < SPLIT[0]: continue
            tr.append(dict(kind='B' if dl <= SPLIT[1] else 'F', i=[i], x=[x], m=0.0, last=i, link=i if dl <= SPLIT[1] else None))
    out = []
    for t in tr:
        if t['kind'] in 'LR': continue
        ii = np.array(t['i']);
        if (ii[-1] - ii[0]) * DS < R.LMIN or len(ii) < 0.5 * (ii[-1] - ii[0]): continue
        conn = t['kind'] == 'B' or t.get('end') == 'merge'
        out.append((ii, (np.array(t['x']) + 0.5) * DX - HALF, 1.0, conn))
    xl = (own['L'] + 0.5) * DX - HALF; xr = (own['R'] + 0.5) * DX - HALF
    ok = np.isfinite(xl) & np.isfinite(xr); idx = np.arange(n)
    if ok.sum() >= 2: xl = np.interp(idx, idx[ok], xl[ok]); xr = np.interp(idx, idx[ok], xr[ok])
    kk = int(2 / DS); med = lambda a: np.array([np.median(a[max(0, i - kk):i + kk + 1]) for i in range(n)])
    if MODE == 'dp':                                                                         # reach: farthest row up to which every 5 m window from the bottom has both rails supported in >= 40 % of its rows
        both = (follow.sup['L'] & follow.sup['R']).astype(float); one = (follow.sup['L'] | follow.sup['R']).astype(float); w5 = int(5 / DS)
        def reach_of(a):                                                                     # farthest row before the first 10 m stretch whose 5 m windows all have < 40 % support
            fr = np.convolve(a, np.ones(w5) / w5, 'same') >= 0.4; ok = np.nonzero(fr)[0]
            if not len(ok): return 0
            gaps = np.nonzero(np.diff(ok) > int(10 / DS))[0]; return int(ok[gaps[0]] if len(gaps) else ok[-1])
        follow.reach = (reach_of(both), reach_of(one), int(follow.sup['L'].sum()), int(follow.sup['R'].sum()))
        G_HIST.append(own_dp.G_far)
    else:
        follow.reach = (min(tr[0]['last'], tr[1]['last']), max(tr[0]['last'], tr[1]['last']), len(tr[0]['i']), len(tr[1]['i']))
    follow.own_pts = (np.array(tr[0]['i']), np.array(tr[1]['i'])) if MODE != 'dp' else (np.nonzero(follow.sup['L'])[0], np.nonzero(follow.sup['R'])[0])
    return out, med(xl), med(xr)


def spans_of(W, Wm, s_first):
    L, xl, xr = follow(W, Wm); n = len(W)
    if not (np.isfinite(xl).all() and np.isfinite(xr).all()): return [], L, xl, xr, [], 1.0
    # wideness relative to the LOCAL gauge: every line is re-expressed across the track in units of the gauge between our two followed rails at
    # that row (offset from their middle / their distance x 1.435 m). The offset across a row and the gauge across the same row are both
    # slanted by the rails' local direction and scaled by perspective, so the ratio is the width perpendicular to the rails, curves cancelled.
    gw = np.maximum(xr - xl, 0.5 * GAUGE); xc = 0.5 * (xl + xr); gscale = float(np.median(gw)) / GAUGE
    nz = lambda ii, xx: (xx - xc[ii]) / gw[ii] * GAUGE
    Ls = [(ii, nz(ii, xx), sg) for ii, xx, sg, conn in L]
    xl0, xr0 = xl, xr; xl, xr = np.full(n, -GAUGE / 2), np.full(n, GAUGE / 2)
    ev = sorted(R.switch_rails(Ls, xl, xr), key=lambda e: e['meet']); groups = []; out = []
    for e in ev:
        if groups and groups[-1][0]['opens'] == e['opens'] and (e['meet'] - groups[-1][-1]['meet']) * DS <= R.JOIN: groups[-1].append(e)
        else: groups.append([e])
    for g in groups:
        if len(g) < R.NG: continue
        if max(e['outd'] for e in g) < OUT_MIN: continue                                    # a switch has a rail that leaves our track (R: lines between our rails alone are flanks, check rails, guard rails)
        o = g[0]['opens']; meets = [e['meet'] for e in g]; tips = min(meets) if o > 0 else max(meets)
        e = max(g, key=lambda e: e['outd']); clear = e['i_far'] + o * max(0.0, R.D_END + GAUGE - max(e['outd'], 0.0)) / e['mf'] / DS
        if ARC:                                                                              # turnout geometry: the outermost switch rail is an arc tangent to our rail at the tips,
            ii, xx = e['line']; ref = xl if e['rail'] == 0 else xr; dd = np.abs(xx - ref[ii]); ss = (ii - tips) * o * DS   # offset d = s^2 / (2 R)
            k = (ss > 2) & (dd > 0.15)
            if k.sum() >= 8:
                Rf = float(np.median(ss[k] ** 2 / (2 * dd[k]))); Rf = float(np.clip(Rf, 60, 3000)); clear = tips + o * np.sqrt(2 * Rf * (R.D_END + GAUGE)) / DS
        if (clear - tips) * o * DS < 10 or tips < -2 / DS: continue
        a, b = sorted((tips, clear)); out.append(dict(s0=round(s_first + a * DS, 1), s1=round(s_first + b * DS, 1), points='s0' if o > 0 else 's1', n=len(g)))
    return out, L, xl0, xr0, ev, gscale


class FollowSpans(R.RailSpans):
    N_LOOKS = int(os.environ.get('R_NL', '3'))

    def update(self, im, vh, prof, odo, mask):
        self._sp = None; s = strip_of(im, vh, prof, odo, self.g)
        if s is None or mask is None: return []
        i0, W, mx, my = s; Wm = cv2.remap(mask, mx, my, cv2.INTER_NEAREST, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
        sp, L, xl, xr, ev, gs = spans_of(W, Wm, i0 * DS); self.last = (i0 * DS, W, Wm, L, xl, xr, ev, sp, gs)
        a, b, nl, nr = follow.reach; self.reach = dict(z_both=round(i0 * DS + a * DS - odo, 1), z_one=round(i0 * DS + b * DS - odo, 1), z0=round(i0 * DS - odo, 1), fill=round(min(nl, nr) / max(a, 1), 2), gs=round(gs, 3), G=int(own_dp.G_far))
        for q in sp:
            tips = q[q['points']]; self.looks.append(dict(q, tips=tips, clear=q['s1' if q['points'] == 's0' else 's0'], z=tips - odo, zc=q['s1' if q['points'] == 's0' else 's0'] - odo, s_far=i0 * DS + len(W) * DS, s_near=i0 * DS))
        return sp


def mask_path(pkn, f):
    p = f.get('rail')
    if p and os.path.exists(p): return p
    return os.path.expanduser('~/night_b/data/masks/own/rail/%s.png' % f.get('stem', ''))


def run(pkn, od):
    pk, g, L = R.packs(pkn); S = FollowSpans(g); H = []; T = []; G_HIST.clear()
    for e in L:
        f = pk['frames'][e['k']]; im = cv2.imread(f['img'], cv2.IMREAD_GRAYSCALE)
        if im is None: continue
        m = cv2.imread(mask_path(pkn, f), cv2.IMREAD_GRAYSCALE)
        if m is not None and m.shape != im.shape: m = cv2.resize(m, (im.shape[1], im.shape[0]), interpolation=cv2.INTER_NEAREST)
        t0 = time.perf_counter(); S.update(im.astype(np.float32), e['vh'], e['prof'], e['odo'], m); sp = S.spans(); T.append(1e3 * (time.perf_counter() - t0))
        H.append(dict(k=e['k'], odo=e['odo'], spans=sp, reach=getattr(S, 'reach', None))); S.reach = None
    json.dump(dict(H=H, looks=S.looks, ms=float(np.median(T)), ms_p95=float(np.percentile(T, 95)), line_m=L[-1]['odo'] - L[0]['odo']), open(os.path.join(od, 'h_%s.json' % pkn), 'w', encoding='utf-8'))
    print(pkn, len(H), 'ms median %.0f p95 %.0f' % (np.median(T), np.percentile(T, 95)), 'final', [(s['s0'], s['s1'], s['points'], s['looks'], s['near']) for s in S.spans()], flush=True)


if __name__ == '__main__':
    os.makedirs(sys.argv[1], exist_ok=True)
    for p in sys.argv[2:]: run(p, sys.argv[1])
