"""python run_sam.py OUT_DIR MODEL STEP PACKAGE... : causal pass over a package's pictures (every STEP-th), per picture:
  our two rails chained with SAM 2.1 (chain.py), then candidate branch rails: SAM prompted on thin ridges beside / between our rails (positive) with our
  rails at that row as negatives; every thin mask (ours included) becomes a line in TRACK coordinates: across = metres from our track's centre,
  measured per row relative to the gauge between our two traced rails (so curves and slant cancel), along = range from the calibration.
Writes OUT_DIR/f_<package>.jsonl: per picture k, odo, z_near, rails' reach, lines [(rows of 0.25 m from z_near, across m)], ms. Spans are built
offline from these (spans_sam.py), so the switch logic can be changed without the GPU. Never reads evaluate.py."""
import json, os, sys, time
import cv2, numpy as np, torch
import common as C, chain as CH

DS = 0.25; HALF_G = CH.GAUGE / 2
B_OUT = 2.6        # m outside our rails where branch seeds are looked for (R: a turnout's far rail is clear at 3.5 m between centres: 2.07 + gauge)
B_OFF = 0.20       # m from our rails a seed must be (R: not our own rail's flank)
B_MAX = 24         # seeds per picture (R: one decoder batch)
B_REL = 0.30       # a seed's ridge response, share of our rails' response at the bottom


def rail_fn(r):
    o = np.argsort(r['ys']); return r['ys'][o], r['xs'][o]


def to_line(m, geo, yl, xl_, yr, xr_, z_near, z_lim, own=None):
    """mask -> (ii, across) taking per row the run farthest from our rails (a branching rail merged with ours keeps its branch)"""
    rows = np.nonzero(m.any(1))[0]; rows = rows[(geo.z(rows) <= z_lim) & (geo.z(rows) >= z_near)]
    if len(rows) < 5: return None
    xL = np.interp(rows, yl, xl_); xR = np.interp(rows, yr, xr_); ii = []; xx = []
    for y, a0, b0 in zip(rows, xL, xR):
        best = None
        if b0 - a0 < 2: continue
        for a, b in CH.runs(m[y]):
            if (b - a) > 3 * geo.px(CH.RAIL_W, y) + 4: continue
            u = ((0.5 * (a + b - 1) - a0) / (b0 - a0) - 0.5) * CH.GAUGE; d = min(abs(u - HALF_G), abs(u + HALF_G))
            if best is None or d > best[0]: best = (d, u)
        if best is not None: ii.append((geo.z(y) - z_near) / DS); xx.append(best[1])
    if len(ii) < 5: return None
    ii = np.array(ii); xx = np.array(xx); q = np.round(ii).astype(int); out_i = []; out_x = []
    for v in np.unique(q): out_i.append(int(v)); out_x.append(float(np.median(xx[q == v])))
    return out_i, [round(x, 3) for x in out_x]


L_RMS = 0.08      # m: a line's deviation from a quadratic in range (R: a rail is smooth; SAM masks of ballast or a fence zigzag by 0.2 m and more)
L_DUP = 0.10      # m: two lines this close over half of the shorter one are one line (R: several seeds on the same rail)


def clean(lines):
    keep = []
    for l in lines:
        i = np.array(l['ii'], float); x = np.array(l['x'])
        if len(i) < 8: continue
        if l['src'] != 'own':
            p = np.polyfit(i, x, 2); r = x - np.polyval(p, i)
            if np.sqrt(np.mean(r ** 2)) > L_RMS: continue
        dup = False
        for k in keep:
            ki = np.array(k['ii']); kx = np.array(k['x']); c, a, b = np.intersect1d(i.astype(int), ki, return_indices=True)
            if len(c) > 0.5 * min(len(i), len(ki)) and np.median(np.abs(x[a] - kx[b])) < L_DUP:
                dup = True
                if k['src'] != 'own' and len(i) > len(ki): k.update(l)
                break
        if not dup: keep.append(dict(l))
    return keep


def frame(sam, bgr, e, g, prev_c=None):
    H, W = bgr.shape[:2]; geo = CH.Geo(g, e['vh'], H, W); gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY); T = CH.tophat(gray)
    sam.set_image(bgr[:, :, ::-1].copy()); z_near = float(geo.z(H - 12))
    xl, xr, _, _ = C.rails_at(e, g, [z_near]); c = 0.5 * (xl[0] + xr[0]) if prev_c is None else prev_c
    pair, _ = CH.seed_pair(T, geo, c, g['U_VP'])
    if pair is None: return None
    R = CH.chain_both(sam, T, geo, pair, g['U_VP'])
    return branches(sam, T, geo, R, z_near, pair, do_seeds=True)


def branches(sam, T, geo, R, z_near, pair, do_seeds=True):
    """lines (own masks + SAM on ridge seeds beside our rails) in track coordinates; sam must hold this picture's embedding if do_seeds"""
    H = geo.H
    yl, xl_ = rail_fn(R[0]); yr, xr_ = rail_fn(R[1])
    lo = 0 if R[0]['z_far'] >= R[1]['z_far'] else 1; z_lim = min(R[lo]['z_far'] + 10.0, CH.ZMAX)
    Y = [yl, yr]; X = [xl_, xr_]
    if len(yl) > 30 and len(yr) > 30:
        f = CH.fit(list(Y[lo][::-1]), list(X[lo][::-1])); ye = np.arange(int(geo.y(z_lim)), int(Y[lo][0]))   # the longer rail: along its fitted curve, 10 m
        if len(ye): Y[lo], X[lo] = np.concatenate([ye, Y[lo]]), np.concatenate([f(ye), X[lo]])
        sh = 1 - lo; yo = np.arange(max(Y[0][0], Y[1][0]), min(Y[0][-1], Y[1][-1]) + 1)                       # gauge in px per (F/z) where both are traced
        k = float(np.median((np.interp(yo, Y[1], X[1]) - np.interp(yo, Y[0], X[0])) / (geo.F / geo.z(yo)))) if len(yo) > 5 else CH.GAUGE + CH.RAIL_W
        ye = np.arange(int(geo.y(z_lim)), int(Y[sh][0]))                                                         # the shorter rail: the longer one minus one gauge
        if len(ye): Y[sh], X[sh] = np.concatenate([ye, Y[sh]]), np.concatenate([np.interp(ye, Y[lo], X[lo]) + (k if sh == 1 else -k) * geo.F / geo.z(ye), X[sh]])
    yl, xl_, yr, xr_ = Y[0], X[0], Y[1], X[1]
    ref = float(np.median([CH.resp_at(T, geo, H - 12, np.array([p]))[0] for p in pair]))
    seeds = []
    for z in np.arange(z_near + 3, min(z_lim, 160.0), 4.0):
        y = geo.y(z); a0 = np.interp(y, yl, xl_); b0 = np.interp(y, yr, xr_); gp = b0 - a0; mpx = gp / CH.GAUGE
        if gp < 4: continue
        xs = np.arange(int(a0 - B_OUT * mpx), int(b0 + B_OUT * mpx) + 1); r = CH.resp_at(T, geo, y, xs); r = cv2.GaussianBlur(r[None], (0, 0), 1.0)[0]
        for j in range(2, len(xs) - 2):
            if r[j] < B_REL * ref or r[j] < r[j - 2:j + 3].max(): continue
            x = xs[j]
            if min(abs(x - a0), abs(x - b0)) < B_OFF * mpx: continue
            seeds.append((float(r[j]), float(x), float(y), a0, b0))
    seeds = sorted(seeds, key=lambda s: -s[0])[:B_MAX]; lines = []
    for r in R:
        if r['mask'] is not None:
            l = to_line(r['mask'], geo, yl, xl_, yr, xr_, z_near, z_lim)
            if l: lines.append(dict(src='own', ii=l[0], x=l[1]))
    if seeds and do_seeds:
        objs = [([(x, y)] + [(a0, y), (b0, y)], [1, 0, 0]) for _, x, y, a0, b0 in seeds]
        for (M, S), sd in zip(sam.masks(objs), seeds):
            for j in np.argsort(-S):
                m = M[j]
                if not m[int(sd[2]), max(0, int(sd[1]) - 2):int(sd[1]) + 3].any() or not CH.thin(m, geo): continue
                l = to_line(m, geo, yl, xl_, yr, xr_, z_near, z_lim)
                if l and (l[0][-1] - l[0][0]) * DS >= 4.0: lines.append(dict(src='seed', ii=l[0], x=l[1], seed=[round(sd[1], 1), round(sd[2], 1)]))
                break
    lines = clean(lines)
    frame.last = (R, seeds, (yl, xl_, yr, xr_))
    return dict(z_near=round(z_near, 2), zL=round(R[0]['z_far'], 1), zR=round(R[1]['z_far'], 1), z_lim=round(z_lim, 1), pair=pair, lines=lines,
                railL=[[int(y), round(float(x), 1)] for y, x in zip(R[0]['ys'][::4], R[0]['xs'][::4])], railR=[[int(y), round(float(x), 1)] for y, x in zip(R[1]['ys'][::4], R[1]['xs'][::4])],
                c=0.5 * (pair[0] + pair[1]))


if __name__ == '__main__':
    od, mid, step = sys.argv[1], sys.argv[2], int(sys.argv[3]); os.makedirs(od, exist_ok=True); sam = CH.Sam(mid)
    for pkn in sys.argv[4:]:
        pk, g, L = C.load(pkn); fo = open(os.path.join(od, 'f_%s.jsonl' % pkn), 'w', encoding='utf-8'); prev = None; T = []
        for e in L[::step]:
            bgr = cv2.imread(C.img_path(pk, e['k']))
            if bgr is None: continue
            torch.cuda.synchronize(); t0 = time.perf_counter(); r = frame(sam, bgr, e, g, prev); torch.cuda.synchronize(); ms = 1e3 * (time.perf_counter() - t0); T.append(ms)
            if r is None: prev = None; fo.write(json.dumps(dict(k=e['k'], odo=e['odo'], ms=round(ms))) + '\n'); continue
            prev = r['c']; r.update(k=e['k'], odo=e['odo'], ms=round(ms)); fo.write(json.dumps(r) + '\n'); fo.flush()
        fo.close(); print(pkn, len(T), 'ms median %.0f p95 %.0f' % (np.median(T), np.percentile(T, 95)), flush=True)
