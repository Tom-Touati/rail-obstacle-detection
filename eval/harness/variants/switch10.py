"""Step 10 (the user's idea): a radar echo is a 'switch' when the rail mask shows a switch at its range and NO object stands with its foot in line.

1 Object with its foot IN LINE with the echo (camera evidence at the echo's own distance, on our track):
    whole   a person-labelled piece of the whole-frame mask within CORR m of our track's centre whose lowest row is the echo's foot row
    far     the same in the zoomed far crop of the echo (v25's second look, 200-700 m)
    hole    a hole of the rail mask (railblob) whose foot is within max(5 m, 3 %) of the echo
  A person piece is owned by ONE echo: the one whose foot row (+ OFF rows) is nearest to the piece's lowest row, and only within ROW_TOL rows
  (or the rows of the range rule max(5 m, 3 %), if more). The picture jumps by a few rows between pictures, so single pictures can be wrong:
  the rule below asks for 2 of the last 10.
  The far crop's person term (confidence and class evidence) is given to an echo only when it owns a piece of its crop: two workers standing
  50-75 m BEHIND a switch echo are in the echo's crop, but their feet are 4-7 rows above its foot row and nearer to their own echoes' rows.
  Not built: the upright streak of layer9.py as a third in-line cue.
2 Switch seen in the rail mask, in track coordinates. Per picture row (a distance): OUR piece of rail mask (the run under our expected line) and
  the pieces beside it. A row votes 'switch' for a crop (W track widths across x L metres along, 3 x 3 crops) when inside the crop
    widening   our piece is at least WIDE x one track wide and its width changes by GROW m along the crop (a wedge: a rail pair joining or leaving)
    leaving    a separate piece comes within GAP_NEAR m of ours and that gap changes by GAP_GROW m along the crop (a parallel track keeps its gap)
  Sources: the whole-frame mask and, for echoes 200-700 m ahead, the rail probability of the same zoomed crop (same forward pass as the person
  map). A row counts in a picture when at least KV of the 9 crops agree; its place on the line (odometer + distance) is counted in CELL m cells;
  a cell counted in NEED pictures is a switch (a switch is fixed on the line and is seen again in every picture of the approach).
3 Rule, radar rows only: an echo with a switch cell from NEAR m before it to BEYOND m beyond it with no in-line object in at least OBJ_N of its last OBJ_WIN pictures gets class
  'switch' and at most CAP confidence (below the alarm). An echo that had an in-line object in OBJ_KEEP pictures
  and in half of its pictures stays an object. An echo with an in-line object keeps its class. Hole rows are never touched.
Numbers: CELL / NEED / CAP are forks.py's; OFF and ROW_TOL were measured on the ride's own workers; WIDE, GROW, GAP_*, KV, NEAR, BEYOND, OBJ_* were set on the ride and RailGoerl24 DEV (development data)."""
import os

import cv2
import numpy as np

CELL, NEED, CAP = 5.0, 3, 0.29
NEAR, BEYOND = float(os.environ.get('SW_NEAR', 15.0)), float(os.environ.get('SW_BEYOND', 60.0))      # a switch cell from NEAR m before the echo to BEYOND m beyond it (the echo is the blade end; the rails part beyond it)
WIDTHS, LENGTHS = (1, 2, 3), (20.0, 40.0, 80.0)
WIDE, GROW, GAP_NEAR, GAP_GROW = float(os.environ.get('SW_WIDE', 1.35)), float(os.environ.get('SW_GROW', 0.5)), 1.0, 0.8
KV, FRAC = int(os.environ.get('SW_KV', 6)), float(os.environ.get('SW_FRAC', 0.0))       # FRAC: share of the pictures that judged the cell
CORR, OBJ_N, OBJ_WIN, OBJ_KEEP = 1.6, 2, 10, 5          # OBJ_KEEP: an echo that had an in-line object in this many pictures stays an object (near the train its foot leaves the picture)
OFF, ROW_TOL = float(os.environ.get('SW_OFF', 3.4)), float(os.environ.get('SW_ROWTOL', 3.0))      # rows: lowest row of a person piece minus the formula foot row of its own echo, median and spread on the ride's workers 150-450 m (p10 0.5, p90 7.0)
USE_A, USE_B = os.environ.get('SW_A', '1') == '1', os.environ.get('SW_B', '1') == '1'       # study switches: each test alone
MIN_BAND_PX = float(os.environ.get('SW_MINPX', 6.0))                        # rows where one track is narrower than this say nothing


def rows_of(m, ax, P, rows, f_px=None):
    """per row: (row, Z, pixels per metre, our run (a, b), the other runs [(a, b)]) for rows where a run lies under our expected line"""
    out = []; W = m.shape[1]; f = f_px or P.F_PX
    for v in rows:
        Z = float(ax.Z[v]); k = f / Z; wb = P.RAIL_BAND_W * k
        if wb < MIN_BAND_PX: continue
        d = np.diff(np.concatenate(([0], m[v].astype(np.int8), [0]))); s, e = np.nonzero(d == 1)[0], np.nonzero(d == -1)[0]
        if not len(s): continue
        u = float(ax.u[v]); dist = np.maximum(0, np.maximum(s - u, u - e)); j = int(np.argmin(dist))
        if dist[j] > 0.5 * wb or e[j] - s[j] < 0.4 * wb: continue
        out.append((int(v), Z, k, (int(s[j]), int(e[j])), [(int(a), int(b)) for i, (a, b) in enumerate(zip(s, e)) if i != j and b - a >= 0.2 * wb]))
    return out


def votes(R, P):
    """R = rows_of(...) -> {row: number of the 9 crops that say 'switch' there}"""
    if not R: return {}
    Z = np.array([r[1] for r in R]); out = {}; TW = P.RAIL_BAND_W; feat = {}
    for W in WIDTHS:
        h = 0.5 * TW * (1 + W); wid = []; gap = []
        for v, z, k, (a, b), others in R:
            c = 0.5 * (a + b); lo, hi = c - h * k, c + h * k; wid.append((min(b, hi) - max(a, lo)) / k)
            g = [min(abs(a - ob), abs(oa - b)) / k for oa, ob in others if ob > lo and oa < hi]
            gap.append(min(g) if g else np.inf)
        feat[W] = (np.array(wid), np.array(gap))
    for i, (v, z, k, _, _) in enumerate(R):
        n = 0
        for W in WIDTHS:
            wid, gap = feat[W]
            for L in LENGTHS:
                sel = np.abs(Z - z) <= max(0.5 * L, 1.5 * z * z / P.F_TIMES_H)          # the crop along the track; at least the neighbouring rows where one row is longer than the crop
                w = wid[sel]; g = gap[sel]; gf = g[np.isfinite(g)]
                A = wid[i] >= WIDE * TW and (w >= WIDE * TW).sum() >= 2 and w.max() - w.min() >= GROW
                B = np.isfinite(gap[i]) and gap[i] <= 2 * GAP_NEAR and len(gf) >= 3 and gf.min() <= GAP_NEAR and gf.max() - gf.min() >= GAP_GROW
                n += bool((A and USE_A) or (B and USE_B))
        out[v] = n
    return out


class SwitchMap:
    """switch evidence accumulated in track coordinates"""
    def __init__(self):
        self.n = {'whole': {}, 'zoom': {}}; self.j = {'whole': {}, 'zoom': {}}; self.last = {}

    def add(self, src, R, V, odo):
        seen = set(int((odo + z) // CELL) for v, z, *_ in R if V.get(v, 0) >= KV)
        for c in seen: self.n[src][c] = self.n[src].get(c, 0) + 1
        for c in set(int((odo + z) // CELL) for v, z, *_ in R): self.j[src][c] = self.j[src].get(c, 0) + 1          # pictures in which the cell had a row to judge
        self.last[src] = (R, V, seen); return seen

    def cells(self):
        return sorted({c for k, d in self.n.items() for c, n in d.items() if n >= NEED and n >= FRAC * self.j[k].get(c, 0)})

    def at(self, s):
        """nearest switch cell from NEAR m before this place on the line to BEYOND m beyond it, or None"""
        c = [c for c in self.cells() if s - NEAR <= c * CELL + CELL / 2 <= s + BEYOND]
        return min(c, key=lambda c: abs(c * CELL + CELL / 2 - s)) if c else None


class ZoomAxis:
    """the far crop's rail map as a piece of picture: rows and columns of the source picture"""
    def __init__(self, ax, f, N, FX, FY):
        self.v0, self.u0 = int(round(f[1])) - FY, f[0] - FX; self.N = N
        r = np.clip(np.arange(N) + self.v0, 0, ax.H - 1); self.Z = np.where(np.arange(N) + self.v0 > ax.v_h + 2, ax.Z[r], 1e9); self.u = ax.u[r] - self.u0


def pieces(mask):
    """connected pieces of a boolean map -> [(centre column, top row, lowest row, height)]"""
    n, _, cs, cen = cv2.connectedComponentsWithStats(mask.astype(np.uint8), connectivity=8)
    return [(float(cen[k][0]), int(cs[k, cv2.CC_STAT_TOP]), int(cs[k, cv2.CC_STAT_TOP] + cs[k, cv2.CC_STAT_HEIGHT] - 1), int(cs[k, cv2.CC_STAT_HEIGHT])) for k in range(1, n) if cs[k, cv2.CC_STAT_AREA] >= 2]


def install(V, foot=True, switch=True):
    """V = a Composite variant with the far crop on. foot: the far crop's person term only for the echo that owns the piece; switch: the class rule"""
    import sys
    f0, s0 = V.frame, V.start; S = V.sw10s = dict(map=SwitchMap(), inline={}, hist={}, log=[], zoom=[], dbg=[], kept={}, seen={})

    def start(pk):
        s0(pk); S['map'] = SwitchMap(); S['inline'] = {}; S['hist'] = {}; S['log'] = []; S['zoom'] = []; S['dbg'] = []; S['kept'] = {}; S['seen'] = {}
        far = getattr(V.p, 'far', None)
        if far is None: return
        import crop25 as C
        lut = sys.modules['camera']._person_lut; P = V.P

        class FootInLine:
            def __getattr__(s_, k): return getattr(far, k)

            def __call__(s_, image, view, objs, odo, t_exp, persons):
                out = far(image, view, objs, odo, t_exp, persons); S['inline'] = I = {}; S['zoom'] = []
                T = [(o['tid'], view.row_of(o['z_cam']), o['z_cam']) for o in objs if o['confirmed'] and o['z_cam'] > 5]
                if not T: return out

                def owner(u, bot, top):
                    """the echo whose foot row is nearest to this piece's lowest row (less OFF, where the feet of the ride's persons sit below the formula row),
                    if within ROW_TOL rows or the range rule's rows, on our track and not taller than a person there"""
                    tid, v, z = min(T, key=lambda t: abs(t[1] + OFF - bot))
                    ok = abs(v + OFF - bot) <= max(ROW_TOL, P.F_FOOT * max(5.0, 0.03 * z) / (z * z)) and abs(u - view.centre_at(v)[0]) <= max(CORR * P.F_PX / z, 6.0) and bot - top + 1 <= 1.5 * 1.75 * P.F_PX / z + 2
                    return tid if ok else None
                hw = view.horizon_from_width(); D = dict(T=[(t, round(float(v), 2), round(float(z), 1)) for t, v, z in T], whole=[], far={}, vh=float(view.v_h), hw=hw); S['dbg'].append(D)
                for u, top, bot, h in pieces(lut[view.labels]):                                   # whole-frame person pieces
                    t = owner(u, bot, top); D['whole'].append((round(u, 1), top, bot, t))
                    if t is not None: I.setdefault(t, set()).add('whole')
                past = far.past[-1] if len(far.past) else None; rail = getattr(far.net, 'rail10', None)
                if past is not None and out:
                    for j, (tid, (f, m)) in enumerate(past['maps'].items()):
                        if tid not in out or m is None: continue
                        own = False
                        for x, top, bot, h in pieces(m >= 0.5):
                            t = owner(f[0] + x - C.FX, f[1] + bot - C.FY, f[1] + top - C.FY); own = own or t == tid
                            D['far'].setdefault(tid, []).append((round(f[0] + x - C.FX, 1), round(f[1] + top - C.FY, 1), round(f[1] + bot - C.FY, 1), t, round(float(out[tid]['term']), 2)))
                        if own: I.setdefault(tid, set()).add('far')
                        elif foot and out[tid]['term'] > 0: out[tid]['term'] = 0.0; out[tid]['not_in_line'] = True
                        if rail is not None and j < len(rail): S['zoom'].append((tid, f, rail[j], m))
                return out
        V.p.far = FootInLine()

    def frame(f):
        rows, ms = f0(f); p, P = V.p, V.P; ax = getattr(getattr(p, 'blob', None), 'ax', None)
        if ax is None or f.get('rail') is None: return rows, ms
        import time
        t0 = time.perf_counter(); odo = p.ego.odo_at(f['time_ms'] - P.FRAME_LATENCY_MS); now = p.ego.odo_at(f['time_ms']); M = S['map']
        m = f['rail'] >= 128; top = int(ax.v_h) + 3
        R = rows_of(m, ax, P, range(top, ax.H)); Vt = votes(R, P); seen = M.add('whole', R, Vt, odo); zs = set()
        try:
            import crop25 as C
            for tid, fz, rail, _ in S['zoom']:
                za = ZoomAxis(ax, fz, C.N, C.FX, C.FY); Rz = rows_of(rail >= 0.5, za, P, [y for y in range(C.N) if za.Z[y] < 1e8]); zs |= M.add('zoom', Rz, votes(Rz, P), odo)
        except ImportError: pass
        holes = [b['z_foot'] for b in getattr(p.blob, 'blobs', []) if 'tid' in b]; spd = p.ego.speed() if p.ego.ready() else 0.0
        for r in rows:
            if r['id'][0] != 'r': continue
            tid = int(r['id'][1:]); z = r['range_m'] + spd * P.FRAME_LATENCY_MS / 1000.0; src = set(S['inline'].get(tid, ()))
            if any(abs(h - z) <= max(5.0, 0.03 * z) for h in holes): src.add('hole')
            H = S['hist'][tid] = (S['hist'].get(tid, []) + [bool(src)])[-OBJ_WIN:]; S['kept'][tid] = S['kept'].get(tid, 0) + bool(src)
            S['seen'][tid] = S['seen'].get(tid, 0) + 1; obj = sum(H) >= OBJ_N or (S['kept'][tid] >= OBJ_KEEP and S['kept'][tid] >= 0.5 * S['seen'][tid]); c = M.at(now + r['range_m'])
            r['_sw'] = [None if c is None else c * CELL, sorted(src), bool(obj), r['class'], r['confidence']]
            if switch and c is not None and not obj: r['class'] = 'switch'; r['confidence'] = min(r['confidence'], CAP)
        S['log'].append((f['index'], odo, sorted(c * CELL for c in seen | zs if c in M.cells()), sorted(c * CELL for c in seen), sorted(c * CELL for c in zs)))
        ms = dict(ms, switch10=round(1e3 * (time.perf_counter() - t0), 2)); return rows, ms
    V.frame, V.start = frame, start
