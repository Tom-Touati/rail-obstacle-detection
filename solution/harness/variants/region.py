"""Step 8: where on OUR track the thing is, read from the rail mask (numpy only; used offline by calib8_set.py and in the system by naming.py).
The rail mask of the segmenter is one filled band per track (about RAIL_BAND_W = 1.7 m wide), not two thin rails.
  s            pixels per metre at a ground row v: s = F_PX (v - v_h) / F_FOOT. Camera height in the same units: CAM = F_FOOT / F_PX (2.27 m).
  our band     the run of mask in a row that holds / is nearest to our track's centre
  gauge check  'both of our rails are shown': that run is one track wide (0.7-1.3 band widths) and centred within a quarter band of the point,
               at the foot row and at rows 2 and 4 px (at least 3 and 6 % of a metre) above and below. At a switch the run may be wider
               (a branch joins): then at least 0.35 band widths of mask on each side of the point.
  region       (x0, y0, x1, y1) in frame pixels: what the highlight is drawn around
                 hole row    the hole's own rows and columns (railblob 'reg'), an open top extended to H_NOM
                 radar row   the band's stretch at that distance, H_NOM tall; with a proposal (region_dip): the box around the pixels of
                             that stretch the segmenter is least sure are rail
                 label box   the box, its columns cut to the band widened by a quarter on each side; None if it does not touch the band
  band rows    for every frame row the (left, right) edge of our band: the mask's run where it is one track wide and near the expected line,
               else the expected line (centre fitted through the trusted rows, width from s)
  branch       at a switch: the centre of the other rail band beside ours at that row (a separate run within 3 band widths, or the far part of
               a merged run), from the mask, not a fixed offset
  references   boxes of clear track before / beyond the thing that do not show it (see refs())"""
import numpy as np

BAND_W, H_NOM = 1.70, 1.8
ONE = (0.7, 1.3)


def runs(row):
    d = np.diff(np.concatenate(([0], row.astype(np.int8), [0]))); return list(zip(np.nonzero(d == 1)[0], np.nonzero(d == -1)[0]))      # [a, b)


def our_run(m, u, v, wb):
    """the run of row v that holds u, else the nearest within one band width; None if there is none"""
    v = int(round(v))
    if not 0 <= v < m.shape[0]: return None
    a0, b0 = int(max(0, u - 4 * wb)), int(min(m.shape[1], u + 4 * wb + 1)); best = None
    for a, b in runs(m[v, a0:b0]):
        a, b = a + a0, b + a0; d = 0.0 if a <= u < b else min(abs(u - a), abs(u - b))
        if d <= wb and (best is None or d < best[0]): best = (d, a, b)
    return best and (best[1], best[2])


def gauge_ok(m, u, v, s, switch=False):
    wb = BAND_W * s
    for dv in (0, -max(2, round(.03 * s)), max(2, round(.03 * s)), -max(4, round(.06 * s)), max(4, round(.06 * s))):
        r = our_run(m, u, v + dv, wb)
        if r is None: return False
        a, b = r; w = b - a
        if switch:
            if w < ONE[0] * wb or u - a < 0.35 * wb or b - u < 0.35 * wb: return False
        elif not (ONE[0] * wb <= w <= ONE[1] * wb and abs(0.5 * (a + b) - u) <= 0.25 * wb): return False
    return True


def centre_line(m, vh, u0, k):
    """our track's centre per row (NaN where the mask does not show one whole track), followed from the bottom row up.
    k = F_PX / F_FOOT (pixels per metre per row below the horizon). Starts at the one-track-wide run nearest to u0 in the lowest rows."""
    H, W = m.shape; u = np.full(H, np.nan); c = None; lost = 0
    for v in range(H - 2, int(vh) + 4, -1):
        wb = BAND_W * k * (v - vh)
        if wb < 3: break
        if c is None:
            cand = [(abs(0.5 * (a + b) - u0), 0.5 * (a + b)) for a, b in runs(m[v]) if ONE[0] * wb <= b - a <= ONE[1] * wb and abs(0.5 * (a + b) - u0) < 1.5 * wb and a > 0 and b < W]
            if cand: c = min(cand)[1]; u[v] = c
            continue
        r = our_run(m, c, v, wb)
        if r is not None and ONE[0] * wb <= r[1] - r[0] <= ONE[1] * wb and abs(0.5 * (r[0] + r[1]) - c) <= max(2.0, 0.25 * wb): c = 0.5 * (r[0] + r[1]); u[v] = c; lost = 0
        elif r is not None and r[1] - r[0] > ONE[1] * wb and r[0] <= c < r[1]:                    # merged with a branch: keep our side, not marked as one track
            lost += 1; c = float(np.clip(c, r[0] + 0.5 * wb, r[1] - 0.5 * wb)) if r[1] - r[0] >= wb else c
        else: lost += 1
        if lost > max(12, 0.5 * k * (v - vh) * 4): c = None; lost = 0                             # more than about 4 m of line without one whole track: start again
    return u


def band_rows(m, u, v, s, cam, y0, y1):
    """(lo, hi) arrays over rows y0..y1 (frame rows): our band's edges. (u, v) = a point of our track's centre on the ground, s px per metre there."""
    vh = v - s * cam; ys = np.arange(int(y0), int(y1) + 1); sc = np.maximum(ys - vh, 0.0) / cam; wb = BAND_W * sc
    seen = np.full((len(ys), 2), np.nan); c = u
    order = sorted(range(len(ys)), key=lambda i: abs(ys[i] - v))                                   # outwards from the point
    last = {1: u, -1: u}
    for i in order:
        y = ys[i]
        if wb[i] < 2 or not 0 <= y < m.shape[0]: continue
        side = 1 if y >= v else -1; r = our_run(m, last[side], y, wb[i]) if m is not None else None
        if r is not None and ONE[0] * wb[i] <= r[1] - r[0] <= ONE[1] * wb[i] and abs(0.5 * (r[0] + r[1]) - last[side]) <= max(2.0, 0.3 * wb[i]):
            seen[i] = r; last[side] = 0.5 * (r[0] + r[1])
    ok = np.isfinite(seen[:, 0]); cen = np.full(len(ys), float(u))
    near = ok & (np.abs(ys - v) <= 2.5 * max(s, 4.0))
    if near.sum() >= 4:                                                                            # expected line: straight in the picture through the point; slope = median over the trusted rows near it
        dy = ys[near] - v; dx = 0.5 * (seen[near, 0] + seen[near, 1]) - u; far = np.abs(dy) >= 0.3 * max(s, 4.0)
        if far.sum() >= 2: cen = u + float(np.clip(np.median(dx[far] / dy[far]), -3, 3)) * (ys - v)
    lo = np.where(ok, seen[:, 0], cen - wb / 2); hi = np.where(ok, seen[:, 1], cen + wb / 2); lo[wb < 2] = np.nan; hi[wb < 2] = np.nan
    return ys, lo, hi


def region_band(u, v, s, h=H_NOM):
    return (u - 0.5 * BAND_W * s, v - h * s, u + 0.5 * BAND_W * s, v)


def region_box(box, u, s):
    """labelled box associated with our band (centre u, s px per metre at the box's foot row); None if it stands beside the band"""
    x0, y0, x1, y1 = box; a, b = u - 0.75 * BAND_W * s, u + 0.75 * BAND_W * s
    if min(x1, u + 0.5 * BAND_W * s) - max(x0, u - 0.5 * BAND_W * s) <= 0: return None
    return (max(x0, a), y0, min(x1, b), y1)


def region_hole(b, ax, P, lat, h=H_NOM):
    """a railblob hole (its 'reg': row -> (i, j) cells of `lat` metres across) as a frame box; open top: as high as a thing of height h"""
    k = P.F_PX / ax.Z; xs0 = [ax.u[r] + (lat[i] - .025) * k[r] for r, (i, j) in b['reg'].items()]; xs1 = [ax.u[r] + (lat[j] + .025) * k[r] for r, (i, j) in b['reg'].items()]
    y1 = float(b['r1']) + 1; y0 = float(b['r0'])
    if b.get('open_top'): y0 = min(y0, y1 - h * k[int(b['r1'])])
    return (float(min(xs0)), y0, float(max(xs1)), y1)


def region_dip(rail, u, v, s, h=H_NOM, seen=0.8 * 255, min_px=6):
    """region proposal for a row without a hole (a radar echo): inside our band's stretch at that distance, the box around the pixels the
    segmenter is least sure are rail (probability below `seen`, the blob layer's own level, but with no size or score demand). Falls back to
    the whole stretch when fewer than min_px such pixels exist or they fill more than 60 % of it (then nothing stands out)."""
    x0, y0, x1, y1 = region_band(u, v, s, h); H, W = rail.shape; a, b, c, d = int(max(0, x0 + 0.1 * BAND_W * s)), int(max(0, y0)), int(min(W, x1 - 0.1 * BAND_W * s + 1)), int(min(H, y1 + 1))
    if c - a < 3 or d - b < 3: return (x0, y0, x1, y1), False
    low = rail[b:d, a:c] < seen; n = int(low.sum())
    if n < min_px or n > 0.6 * low.size: return (x0, y0, x1, y1), False
    ys, xs = np.nonzero(low); return (float(a + xs.min()), float(b + ys.min()), float(a + xs.max() + 1), float(b + ys.max() + 1)), True


def branch_at(m, u, v, s):
    """centre of the branch rail's band beside ours at row v, or None"""
    wb = BAND_W * s; v = int(round(v))
    if not 0 <= v < m.shape[0]: return None
    r = our_run(m, u, v, wb)
    if r is not None and r[1] - r[0] >= 1.5 * wb:                                                  # merged run: the part beyond our own band
        left, right = (u - 0.5 * wb) - r[0], r[1] - (u + 0.5 * wb)
        if max(left, right) >= 0.5 * wb: return float(r[0] + 0.5 * wb) if left > right else float(r[1] - 0.5 * wb)
    a0, b0 = int(max(0, u - 3 * wb)), int(min(m.shape[1], u + 3 * wb + 1)); best = None
    for a, b in runs(m[v, a0:b0]):
        a, b = a + a0, b + a0
        if r is not None and (a, b) == r: continue
        if b - a >= wb / 3 and (best is None or abs(0.5 * (a + b) - u) < abs(best - u)): best = 0.5 * (a + b)
    return best


def overlap(box, reg):
    """share of the region's area inside the square box (x0, y0, side)"""
    x0, y0, sd = box; w = min(reg[2], x0 + sd) - max(reg[0], x0); h = min(reg[3], y0 + sd) - max(reg[1], y0)
    return max(0.0, w) * max(0.0, h) / max(1e-6, (reg[2] - reg[0]) * (reg[3] - reg[1]))


def refs(boxfn, centre, v, s, cam, reg, H, busy=(), factors=(0.8, 1.25, 1.6, 2.0, 2.5, 3.2), max_ov=0.05):
    """reference boxes of our own track in the same picture: the same crop construction (boxfn(u, v, s) -> (x0, y0, side)) at `factor` times the
    thing's distance. A box is used only if it shows (almost) nothing of the region, lies in the picture, our track's centre is known there
    (centre(row) -> u or NaN) and no other row / hole / echo stands there (busy = rows of such things, with their s). At most one nearer and
    one farther box, the nearest valid of each. -> [(factor, box)]
    A crop that is 2.8 m tall with its foot on the ground always reaches the horizon (the camera is 2.27 m up), so a NEARER reference on a
    straight track always shows the thing; a FARTHER one is free only for low things: factor > 2.67 / (2.27 - height)."""
    vh = v - s * cam; out = []
    for near in (True, False):
        for f in sorted([x for x in factors if (x < 1) == near], key=lambda x: abs(np.log(x))):
            v2 = vh + (v - vh) / f; s2 = s / f
            if not vh + 3 < v2 < H - 2: continue
            u2 = centre(v2)
            if u2 is None or not np.isfinite(u2): continue
            b = boxfn(u2, v2, s2)
            if overlap(b, reg) > max_ov or any(abs(v2 - bv) < 0.5 * max(s2, bs) * 0.2 + 2 for bv, bs in busy): continue
            out.append((f, b)); break
    return out
