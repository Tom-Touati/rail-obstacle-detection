"""Main-rail chaining with SAM 2.1 (image mode) on one picture (exp/rail-sam).
Seed: our two rails at the bottom of the picture = the pair of thin bright ridges one gauge apart nearest to the span log's band centre.
Chain: SAM is prompted with positive points on the rail (negatives: track centre, the other rail); the mask's centre line is traced upward row by row;
a row is accepted only if the mask's run lies on the curve fitted to the rows accepted before (position, angle, curvature: quadratic x(y) over the
last rows), within TOL_M metres across; gaps (no run on the curve) are allowed up to GAP_M metres along the track and are filled along the curve.
When the trace stops, the curve is extrapolated STEP further, snapped to the nearest thin ridge within SNAP_M, and that point is added as a positive
prompt; repeat until ZMAX or MISS failed extensions. Branches: mask runs (of our rails' masks and of SAM prompted on ridge points beside our rails)
that are not on our rails. Never reads evaluate.py."""
import numpy as np, cv2, torch

GAUGE = 1.435
TOL_M = 0.10       # m across: a mask run must lie this close to the fitted curve (R: a rail head is 0.07 m; one cell of fit error)
GAP_M = 8.0        # m along: a rail may be lost this long (R: a sleeper shadow, a joint, a person's legs over the rail)
SNAP_M = 0.12      # m across: an extrapolated prompt is snapped to a ridge within this distance
ZMAX = 300.0       # m: chain stops here
MISS = 3           # failed extensions before the chain stops
RAIL_W = 0.07      # m rail head width


class Geo:
    def __init__(self, g, vh, H, W):
        self.F = g['F_PX']; self.FTH = g['F_TIMES_H']; self.vh = vh; self.H = H; self.W = W

    def z(self, y): return self.FTH / np.maximum(np.asarray(y, float) - self.vh, 1e-3)
    def y(self, z): return self.vh + self.FTH / np.asarray(z, float)
    def px(self, m, y): return m * self.F / self.z(y)          # metres across -> px at row y


def tophat(gray):
    """bright thin-line response at several widths: dict width -> image"""
    out = {}
    for k in (3, 5, 9, 15, 25):
        se = cv2.getStructuringElement(cv2.MORPH_RECT, (2 * k + 1, 1)); out[k] = cv2.morphologyEx(gray, cv2.MORPH_TOPHAT, se).astype(np.float32)
    return out


def resp_at(T, geo, y, xs):
    """ridge response at row y for columns xs, scale picked from the rail head width at that row"""
    w = max(1.0, geo.px(RAIL_W, y)); k = min(T, key=lambda k: abs(k - 1.5 * w)); y = int(round(y)); y0 = max(0, y - 1); y1 = min(geo.H, y + 2)
    xs = np.clip(np.round(xs).astype(int), 0, geo.W - 1); return T[k][y0:y1, xs].mean(0)


def seed_pair(T, geo, c_pred, u_vp, y0=None, n=40):
    """our two rails at the bottom: perspective-aligned ridge sum over n rows, pair one gauge apart nearest to c_pred"""
    y0 = geo.H - 12 if y0 is None else y0; xs = np.arange(geo.W, dtype=float); acc = np.zeros(geo.W, np.float32)
    for dy in range(0, n, 2):
        y = y0 - dy; xx = xs + (u_vp - xs) * dy / (y0 - geo.vh); acc += resp_at(T, geo, y, xx)
    acc = cv2.GaussianBlur(acc[None], (0, 0), 1.5)[0]; pk = [x for x in range(3, geo.W - 3) if acc[x] == acc[x - 3:x + 4].max() and acc[x] > 0]
    pk = sorted(pk, key=lambda x: -acc[x])[:30]; gp = geo.px(GAUGE + RAIL_W, y0); best = None; top = acc[pk[0]] if pk else 1
    for a in pk:
        for b in pk:
            if b <= a or not 0.75 * gp <= b - a <= 1.3 * gp: continue
            s = (acc[a] + acc[b]) / top - 1.5 * abs(0.5 * (a + b) - c_pred) / gp - 1.0 * abs((b - a) / gp - 1)
            if best is None or s > best[0]: best = (s, a, b)
    return (None if best is None else (float(best[1]), float(best[2]))), acc


class Sam:
    def __init__(self, mid, dev='cuda', dtype=torch.float32):
        from transformers import Sam2Model, Sam2Processor
        self.proc = Sam2Processor.from_pretrained(mid); self.model = Sam2Model.from_pretrained(mid).to(dev, dtype).eval(); self.dev = dev; self.dtype = dtype

    def set_image(self, rgb):
        inp = self.proc(images=rgb, return_tensors='pt'); self.osz = inp['original_sizes']; self.H, self.W = rgb.shape[:2]
        with torch.no_grad():
            self.emb = self.model.get_image_embeddings(inp['pixel_values'].to(self.dev, self.dtype))

    def masks(self, objs):
        """objs: list of (points [(x,y)], labels); returns per object (3 masks bool HxW, 3 scores)"""
        n = max(len(p) for p, _ in objs); P = np.zeros((1, len(objs), n, 2), np.float32); Lb = np.full((1, len(objs), n), -10, np.int64)
        for o, (p, l) in enumerate(objs):
            P[0, o, :len(p)] = np.array(p, np.float32) * np.array([1024.0 / self.W, 1024.0 / self.H], np.float32); Lb[0, o, :len(l)] = l
        with torch.no_grad():
            out = self.model(image_embeddings=self.emb, input_points=torch.from_numpy(P).to(self.dev, self.dtype), input_labels=torch.from_numpy(Lb).to(self.dev), multimask_output=True)
            pm = out.pred_masks[0].float()                                                       # objs x 3 x 256 x 256 logits -> full size on the GPU
            m = (torch.nn.functional.interpolate(pm, size=(self.H, self.W), mode='bilinear', align_corners=False) > 0).cpu().numpy()
        s = out.iou_scores[0].float().cpu().numpy()
        return [(m[o], s[o]) for o in range(len(objs))]


def runs(row):
    d = np.diff(np.concatenate([[0], row.astype(np.int8), [0]])); a = np.nonzero(d == 1)[0]; b = np.nonzero(d == -1)[0]; return list(zip(a, b))


def thin(m, geo, k=3.0):
    """a rail-like mask: over its rows, the median row width is under k rail-head widths + 4 px (R: SAM's alternative masks are the ballast strip
    or the whole track; a rail and a branching rail merged stay under this in most rows)"""
    rows = np.nonzero(m.any(1))[0]
    if len(rows) < 5: return False
    rows = rows[::max(1, len(rows) // 60)]; w = m[rows].sum(1); lim = k * geo.px(RAIL_W, rows) + 4
    return float(np.median(w / lim)) <= 1.0


def fit(ys, xs, n=60):
    ys = np.asarray(ys[-n:], float); xs = np.asarray(xs[-n:], float)
    deg = 2 if len(ys) >= 25 and ys.max() - ys.min() > 20 else (1 if len(ys) >= 4 else 0)
    p = np.polyfit(ys, xs, deg) if deg else np.array([xs.mean()]); return np.poly1d(p)


def trace(mask, geo, ys, xs, y_from):
    """extend the accepted (ys, xs) upward through mask from row y_from; returns new ys, xs, filled flags, branch pixels [(y, x_centre, width)]"""
    ys = list(ys); xs = list(xs); fill = [False] * len(ys); br = []; last = ys[-1]; y = int(y_from)
    while y > geo.vh + 2 and geo.z(y) < ZMAX:
        f = fit(ys, xs); xp = f(y); tol = max(1.5, geo.px(TOL_M, y)); wmax = 3 * geo.px(RAIL_W, y) + 4
        R = runs(mask[y]); best = None
        for a, b in R:
            cx = 0.5 * (a + b - 1); dd = abs(cx - xp)
            if dd <= tol + 0.5 * (b - a) and (b - a) <= wmax and (best is None or dd < best[0]): best = (dd, cx)
            elif (b - a) > 1 and geo.px(0.12, y) < dd < geo.px(2.5, y): br.append((y, cx, b - a))
        if best is None:                                            # a wide run holding the curve (stock rail + blade, rail + check rail): keep the curve
            for a, b in R:
                if a - 1 <= xp <= b and (b - a) <= wmax + geo.px(0.35, y): best = (0.0, float(xp)); break
        if best is not None:
            if last - y > 1:                                        # fill the gap along the curve
                for yy in range(last - 1, y, -1): ys.append(yy); xs.append(float(f(yy))); fill.append(True)
            ys.append(y); xs.append(best[1]); fill.append(False); last = y
        elif geo.z(y) - geo.z(last) > GAP_M: break
        y -= 1
    return ys, xs, fill, br


def chain_both(sam, T, geo, pair, u_vp, max_it=14):
    """both rails at once: one batched decoder call per iteration (same logic as chain_rail)"""
    y0 = geo.H - 12; St = []
    for side in (0, 1):
        x0 = pair[side]; other0 = pair[1 - side]; seeds = []
        for dz in (0.0, 0.08, 0.18):
            y = geo.y(geo.z(y0) * (1 + dz)); seeds.append((x0 + (u_vp - x0) * (y0 - y) / (y0 - geo.vh), y))
        cm = 0.5 * (x0 + other0); cen = [(cm + (u_vp - cm) * (y0 - y) / (y0 - geo.vh), y) for _, y in seeds[:2]]
        St.append(dict(side=side, pos=list(seeds), cen=cen + [(other0, y0)], ys=[y0], xs=[x0], fill=[False], miss=0, mask=None, BR=[], it=0, ref=None, done=False))
    for it in range(max_it):
        act = [s for s in St if not s['done']]
        if not act: break
        res = sam.masks([(s['pos'] + s['cen'], [1] * len(s['pos']) + [0] * len(s['cen'])) for s in act])
        for s, (M, S) in zip(act, res):
            s['it'] = it + 1; best = None; px, py = s['pos'][-1]
            for j in range(3):
                m = M[j]
                if not m[int(np.clip(py, 0, geo.H - 1)), max(0, int(px) - 2):int(px) + 3].any() or not thin(m, geo): continue
                if best is None or S[j] > best[0]: best = (S[j], j)
            if best is None: s['miss'] += 1
            else:
                nys, nxs, nf, br = trace(M[best[1]], geo, s['ys'], s['xs'], s['ys'][-1] - 1)
                if len(nys) > len(s['ys']): s['ys'], s['xs'], s['fill'] = nys, nxs, s['fill'] + nf[len(s['fill']):]; s['miss'] = 0; s['mask'] = M[best[1]]
                else:
                    s['miss'] += 1
                    if s['mask'] is None: s['mask'] = M[best[1]]
                s['BR'] += br
            while True:                                             # next prompt (or stop)
                if geo.z(s['ys'][-1]) >= ZMAX * 0.97 or s['miss'] >= MISS: s['done'] = True; break
                z_end = geo.z(s['ys'][-1]); y_next = geo.y(min(z_end + max(4.0, 0.12 * z_end) * (1 + s['miss']), ZMAX))
                if y_next <= geo.vh + 3: s['done'] = True; break
                f = fit(s['ys'], s['xs']); xp = f(y_next); sn = max(1.5, geo.px(SNAP_M, y_next)); xx = np.arange(int(xp - sn), int(xp + sn) + 1); r = resp_at(T, geo, y_next, xx)
                if s['ref'] is None: s['ref'] = float(resp_at(T, geo, s['ys'][0], np.array([s['xs'][0] - 1, s['xs'][0], s['xs'][0] + 1])).max())
                if r.max() < 0.15 * s['ref']: s['miss'] += 1; continue
                s['pos'].append((float(xx[int(np.argmax(r))]), float(y_next))); s['cen'].append((f(y_next) + (1 if s['side'] == 0 else -1) * geo.px(GAUGE / 2, y_next), y_next)); break
    return [dict(ys=np.array(s['ys']), xs=np.array(s['xs']), fill=np.array(s['fill']), z_far=float(geo.z(s['ys'][-1])), n_it=s['it'], branches=s['BR'], mask=s['mask'], prompts=s['pos']) for s in St]


def chain_rail(sam, T, geo, x0, other0, u_vp, side, max_it=14):
    """one of our rails from its bottom position x0; returns dict(ys, xs, fill, z_far, n_it, branches, mask)"""
    y0 = geo.H - 12; seeds = []
    for dz in (0.0, 0.08, 0.18):                                    # 3 seed points along the line to the vanishing point
        y = geo.y(geo.z(y0) * (1 + dz)); x = x0 + (u_vp - x0) * (y0 - y) / (y0 - geo.vh); seeds.append((x, y))
    cen = [(0.5 * (x0 + other0) + (u_vp - 0.5 * (x0 + other0)) * (y0 - y) / (y0 - geo.vh), y) for _, y in seeds[:2]]
    oth = [(other0, y0)]
    pos = list(seeds); ys = [y0]; xs = [x0]; fill = [False]; miss = 0; mask = None; BR = []; it = 0; ref = None
    for it in range(max_it):
        (M, S), = sam.masks([(pos + cen + oth, [1] * len(pos) + [0] * (len(cen) + len(oth)))])
        best = None
        for j in range(3):                                          # thin masks that hold the newest positive point
            px, py = pos[-1]; m = M[j]
            if not m[int(np.clip(py, 0, geo.H - 1)), max(0, int(px) - 2):int(px) + 3].any(): continue
            if not thin(m, geo): continue
            if best is None or S[j] > best[0]: best = (S[j], j)
        if best is None: miss += 1
        else:
            mask = M[best[1]]; nys, nxs, nf, br = trace(mask, geo, ys, xs, ys[-1] - 1)
            if len(nys) > len(ys): ys, xs, fill = nys, nxs, fill + nf[len(fill):]; miss = 0
            else: miss += 1
            BR += br
        if geo.z(ys[-1]) >= ZMAX * 0.97 or miss >= MISS: break
        z_end = geo.z(ys[-1]); z_next = z_end + max(4.0, 0.12 * z_end) * (1 + miss); y_next = geo.y(min(z_next, ZMAX))
        if y_next <= geo.vh + 3: break
        f = fit(ys, xs); xp = f(y_next); sn = max(1.5, geo.px(SNAP_M, y_next)); xx = np.arange(int(xp - sn), int(xp + sn) + 1); r = resp_at(T, geo, y_next, xx)
        if ref is None: ref = np.median(resp_at(T, geo, ys[0], np.array([xs[0] - 1, xs[0], xs[0] + 1])).max(keepdims=True))
        if r.max() < 0.15 * ref: miss += 1; continue
        pos.append((float(xx[int(np.argmax(r))]), float(y_next)))
        ox = f(y_next) + (1 if side == 0 else -1) * geo.px(GAUGE / 2, y_next); cen.append((ox, y_next))
    return dict(ys=np.array(ys), xs=np.array(xs), fill=np.array(fill), z_far=float(geo.z(ys[-1])), n_it=it + 1, branches=BR, mask=mask, prompts=pos)
