"""Step 10 (the user's idea): a radar echo is a 'switch' when the rail mask shows a switch at its range and NO object stands with its foot in line.

1 Object with its foot IN LINE with the echo (camera evidence at the echo's own distance, on our track):
    whole   a person-labelled piece of the whole-frame mask within CORR m of our track's centre whose lowest row is the echo's foot row
    far     the same in the zoomed far crop of the echo (v25's second look, 200-700 m)
    hole    a hole of the rail mask (railblob) whose foot is within max(5 m, 3 %) of the echo
  A person piece is owned by ONE echo. Absolute rows cannot say which (the picture jumps by 3-8 rows; 50 m are 2 rows at 500 m), so all pieces of
  a picture are paired with the echoes together: order along the track kept, one common row offset, row DIFFERENCES between pieces matched to
  the differences between the echoes' foot rows (assign()). Single pictures can still be wrong: the rule below asks for 2 of the last OBJ_WIN.
  The far crop's person term (confidence and class evidence) is taken from an echo whose crop shows person pieces (probability 0.5 or more) that
  all belong to other echoes: two workers standing 50-75 m BEHIND a switch echo are in the echo's crop, but they pair with their own echoes.
  Where the crop has only faint person probability and no piece (beyond about 450 m on the ride), nothing can be paired and the term is left
  as it is.
  Not built: the upright streak of layer9.py as a third in-line cue.
2 Switch seen in the rail mask, in track coordinates. Per picture row (a distance): OUR piece of rail mask (the run under our expected line) and
  the pieces beside it. A row votes 'switch' for a crop (W track widths across x L metres along, 3 x 3 crops) when inside the crop
    widening   our piece is at least WIDE x one track wide and its width changes by GROW m along the crop (a wedge: a rail pair joining or leaving)
    leaving    a separate piece comes within GAP_NEAR m of ours and that gap changes by GAP_GROW m along the crop (a parallel track keeps its gap)
  Sources: the whole-frame mask and, for echoes 200-700 m ahead, the rail probability of the same zoomed crop (same forward pass as the person
  map). A row counts in a picture when at least KV of the 9 crops agree; its place on the line (odometer + distance) is counted in CELL m cells;
  a cell counted in NEED pictures is a switch (a switch is fixed on the line and is seen again in every picture of the approach).
  A second test needs no place on the line: the echo's OWN zoomed crop, our piece in the E_BEFORE m before the echo's foot row and in the E_BEYOND m
  beyond it; counted in E_NEED pictures and E_SHARE of the echo's crops.
    SW_ECHO=1  plain before, at least E_WIDE track widths (and E_GROW m more) beyond: the picture of a turnout's blade end. It never fires on the
               ride: around the switch-2 echo our piece is 1.5-1.7 track widths wide on BOTH sides at every range (dropped).
    SW_ECHO=2  E_WIDE track widths wide around the echo and not cut beyond it, with two rows or more on each side (so only under about 450 m).
3 Rule, radar rows only: an echo with a switch cell from NEAR m before it to BEYOND m beyond it with no in-line object in at least OBJ_N of its last OBJ_WIN pictures gets class
  'switch' and at most CAP confidence (below the alarm). An echo that had an in-line object in OBJ_KEEP pictures
  stays an object (near the train its foot leaves the picture). An echo with an in-line object keeps its class. Hole rows are never touched.
Numbers: CELL / NEED / CAP are forks.py's; OFF and ROW_TOL were measured on the ride's own workers; WIDE, GROW, GAP_*, KV, NEAR, BEYOND, OBJ_* were set on the ride and RailGoerl24 DEV (development data)."""
import os

import cv2
import numpy as np

CELL, NEED, CAP = 5.0, 3, 0.29
NEAR, BEYOND = float(os.environ.get('SW_NEAR', 15.0)), float(os.environ.get('SW_BEYOND', 60.0))      # a switch cell from NEAR m before the echo to BEYOND m beyond it (the echo is the blade end; the rails part beyond it)
WIDTHS, LENGTHS = (1, 2, 3), (20.0, 40.0, 80.0)
WIDE, GROW, GAP_NEAR, GAP_GROW = float(os.environ.get('SW_WIDE', 1.35)), float(os.environ.get('SW_GROW', 0.5)), 1.0, 0.8
KV, FRAC = int(os.environ.get('SW_KV', 6)), float(os.environ.get('SW_FRAC', 0.0))       # FRAC: share of the pictures that judged the cell
CORR, OBJ_N, OBJ_WIN, OBJ_KEEP = 1.6, 2, int(os.environ.get('SW_OBJWIN', 20)), 5          # OBJ_KEEP: an echo that had an in-line object in this many pictures stays an object (near the train its foot leaves the picture)
OFF, ROW_TOL = float(os.environ.get('SW_OFF', 3.4)), float(os.environ.get('SW_ROWTOL', 2.0))      # rows: lowest row of a person piece minus the formula foot row of its own echo, median and spread on the ride's workers 150-450 m (p10 0.5, p90 7.0)
OFF_M = float(os.environ.get('SW_OFFM', 0.0))               # step 11: a part of the offset that shrinks with range, in metres of height on the picture plane at the echo (rows = F_PX * OFF_M / Z); 0 = the constant OFF alone
SIG_R, SIG_D, FREE, MAX_PIECES = 1.0, 3.0, 4.0, 6           # rows: how well two pieces of one picture keep their distance; how far the picture's offset strays from OFF; the price of a piece that is nobody's
PIECE_P = float(os.environ.get('SW_PP', 0.5))             # person probability of the far crop's map from which a pixel belongs to a piece
USE_CELLS, USE_ECHO = os.environ.get('SW_CELLS', '1') == '1', int(os.environ.get('SW_ECHO', '0'))      # the two ways an echo is 'at a switch': a counted cell near it; its own crop shows our rail piece widening beyond it
E_BEFORE, E_BEYOND, E_WIDE, E_GROW, E_NEED, E_SHARE = 40.0, BEYOND, float(os.environ.get('SW_EWIDE', WIDE)), float(os.environ.get('SW_EGROW', GROW)), int(os.environ.get('SW_ENEED', 3)), float(os.environ.get('SW_ESHARE', 0.3))
USE_BODY, BODY_Z = int(os.environ.get('SW_BODY', '0')), 450.0     # 1: always; 2: only nearer than BODY_Z, where the echoes' foot rows are 3 rows or more apart and the order rule can tell them apart
USE_ZOOM = os.environ.get('SW_ZOOM', '1') == '1'            # the far crop's rail map as a second source of the switch map
USE_A, USE_B = os.environ.get('SW_A', '1') == '1', os.environ.get('SW_B', '1') == '1'       # study switches: each test alone
MIN_BAND_PX = float(os.environ.get('SW_MINPX', 6.0))
STRICT = os.environ.get('SW_STRICT') == '1'                # step 11: 'object in line' = a piece of ANY non-background label (whole frame and zoomed crop), not only a person piece: a thing lying on a switch must keep its echo
ROW_M = float(os.environ.get('SW_ROWM', 20.0))            # a row that covers more than this many metres of track cannot place a switch on the line (460 m ahead in the ride's camera; 15 in the first step-10 table)                        # rows where one track is narrower than this say nothing


def rows_of(m, ax, P, rows, f_px=None, row_m=None):
    """per row: (row, Z, pixels per metre, our run (a, b), the other runs [(a, b)]) for rows where a run lies under our expected line"""
    out = []; W = m.shape[1]; f = f_px or P.F_PX
    for v in rows:
        Z = float(ax.Z[v]); k = f / Z; wb = P.RAIL_BAND_W * k
        if wb < MIN_BAND_PX or Z * Z / P.F_TIMES_H > (ROW_M if row_m is None else row_m): continue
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


def key(sw10):
    """every setting of this file, for the cache key of a variant"""
    return '_'.join(str(x) for x in (int(sw10['foot']), int(sw10['switch']), NEAR, BEYOND, WIDE, GROW, KV, FRAC, OFF, ROW_TOL, MIN_BAND_PX, ROW_M, int(USE_ZOOM), PIECE_P, int(USE_CELLS), int(USE_ECHO), E_WIDE, E_GROW, E_NEED, E_SHARE, int(USE_BODY), OBJ_WIN) + ((OFF_M,) if OFF_M else ()) + (('strict',) if STRICT else ()))


def pieces(mask):
    """connected pieces of a boolean map -> [(centre column, top row, lowest row, height)]"""
    n, _, cs, cen = cv2.connectedComponentsWithStats(mask.astype(np.uint8), connectivity=8)
    return [(float(cen[k][0]), int(cs[k, cv2.CC_STAT_TOP]), int(cs[k, cv2.CC_STAT_TOP] + cs[k, cv2.CC_STAT_HEIGHT] - 1), int(cs[k, cv2.CC_STAT_HEIGHT])) for k in range(1, n) if cs[k, cv2.CC_STAT_AREA] >= 2]


FPX = [4655.0]                                            # the focal length of the recording being played (set in install's start)


def assign(K, E, fit):
    """K = person pieces [u, top, lowest row, sources], lowest first; E = echoes (id, foot row, range), nearest first -> the echo id (or None) of each piece.
    The pieces keep their ORDER along the track (a piece higher in the picture is never given a nearer echo), all pieces share ONE row offset d (the
    picture's jump), and d should be near OFF: the cheapest such pairing in  sum((row - foot row - d)^2 / SIG_R^2) + (d - OFF)^2 / SIG_D^2 + FREE per
    unpaired piece. A paired piece counts when it is within ROW_TOL rows after the offset."""
    best = [None, 1e18]; n = len(K); X = [OFF_M * FPX[0] / max(e[2], 1.0) for e in E]          # the range-dependent part of each echo's offset (0 by default)

    def go(i, lo, res, free, pick):
        if i == n:
            d = (sum(res) / SIG_R ** 2 + OFF / SIG_D ** 2) / (len(res) / SIG_R ** 2 + 1 / SIG_D ** 2) if res else OFF
            c = sum((r - d) ** 2 for r in res) / SIG_R ** 2 + (d - OFF) ** 2 / SIG_D ** 2 + FREE * free
            if c < best[1]: best[0], best[1] = [None if j is None or abs(K[a][2] - E[j][1] - X[j] - d) > ROW_TOL else E[j][0] for a, j in enumerate(pick)], c
            return
        go(i + 1, lo, res, free + 1, pick + [None])
        for j in range(lo, len(E)):
            if fit(K[i], E[j]): go(i + 1, j, res + [K[i][2] - E[j][1] - X[j]], free, pick + [j])
    go(0, 0, [], 0, []); return best[0] or [None] * n


def install(V, foot=True, switch=True):
    """V = a Composite variant with the far crop on. foot: the far crop's person term only for the echo that owns the piece; switch: the class rule"""
    import sys
    f0, s0 = V.frame, V.start; S = V.sw10s = dict(map=SwitchMap(), inline={}, hist={}, log=[], zoom=[], dbg=[], kept={}, seen={}, echo={}, elog=[])

    def start(pk):
        s0(pk); S['map'] = SwitchMap(); S['inline'] = {}; S['hist'] = {}; S['log'] = []; S['zoom'] = []; S['dbg'] = []; S['kept'] = {}; S['seen'] = {}; S['echo'] = {}; S['elog'] = []; V._sw10_out = set()
        far = getattr(V.p, 'far', None)
        if far is None: return
        import crop25 as C
        lut = ~sys.modules['camera']._bg_lut if (os.environ.get('SW_ANY') == '1' or STRICT) else sys.modules['camera']._person_lut; P = V.P      # SW_ANY=1 (step 11): pieces of ANY non-background label, not only person
        FPX[0] = float(P.F_PX)

        class FootInLine:
            def __getattr__(s_, k): return getattr(far, k)

            def __call__(s_, image, view, objs, odo, t_exp, persons):
                out = far(image, view, objs, odo, t_exp, persons); S['inline'] = I = {}; S['zoom'] = []
                T = [(o['tid'], view.row_of(o['z_cam']), o['z_cam']) for o in objs if o['confirmed'] and o['z_cam'] > 5]
                if not T: return out

                import crop25 as C
                E = sorted(T, key=lambda t: -t[1]); cen = {t: view.centre_at(v)[0] for t, v, z in E}; past = far.past[-1] if len(far.past) and out else None
                rail = getattr(far.net, 'rail10', None); Q = [(u, top, bot, 'whole') for u, top, bot, h in pieces(lut[view.labels])]
                if past is not None:
                    for j, (tid, (f, m)) in enumerate(past['maps'].items()):
                        if tid not in out or m is None: continue
                        Q += [(f[0] + x - C.FX, f[1] + top - C.FY, f[1] + bot - C.FY, tid) for x, top, bot, h in pieces(m >= PIECE_P)]
                        if rail is not None and j < len(rail): S['zoom'].append((tid, f, rail[j], m))
                        ob_ = getattr(far.net, 'obj10', None)
                        if STRICT and ob_ is not None and j < len(ob_) and ob_[j] is not None: Q += [(f[0] + x - C.FX, f[1] + top - C.FY, f[1] + bot - C.FY, tid) for x, top, bot, h in pieces(ob_[j] >= PIECE_P)]      # any-object pieces of the zoomed crop
                fit = lambda q, t: abs(q[0] - cen[t[0]]) <= max(CORR * P.F_PX / t[2], 6.0) and q[2] - q[1] + 1 <= 1.5 * 1.75 * P.F_PX / t[2] + 2      # on our track at that echo, and not taller than a person there
                Q = sorted((q for q in Q if any(fit(q, t) for t in E)), key=lambda q: -(q[2] - q[1])); K = []
                for q in Q:                                                                       # the same person seen in the whole frame and in several crops is one piece
                    k = next((k for k in K if abs(k[0] - q[0]) <= 3 and abs(k[2] - q[2]) <= 2), None)
                    if k is None: K.append([q[0], q[1], q[2], {q[3]}])
                    else: k[3].add(q[3])
                K = sorted(K[:MAX_PIECES], key=lambda k: -k[2]); own = assign(K, E, fit)
                D = dict(T=[(t, round(float(v), 2), round(float(z), 1)) for t, v, z in T], whole=[], far={}, vh=float(view.v_h)); S['dbg'].append(D)
                for k, t in zip(K, own):
                    D['whole'].append((round(float(k[0]), 1), round(float(k[1]), 1), round(float(k[2]), 1), t))
                    if t is not None: I.setdefault(t, set()).update('whole' if x == 'whole' else 'far' for x in k[3])
                for tid in out:
                    D['far'][tid] = [(round(float(k[0]), 1), round(float(k[1]), 1), round(float(k[2]), 1), t, round(float(out[tid]['term']), 2)) for k, t in zip(K, own) if tid in k[3]]
                    if foot and out[tid]['term'] > 0 and tid not in I and D['far'][tid]: out[tid]['term'] = 0.0; out[tid]['not_in_line'] = True      # its crop shows person pieces and all of them are someone else's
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
                za = ZoomAxis(ax, fz, C.N, C.FX, C.FY); ys = [y for y in range(C.N) if za.Z[y] < 1e8]
                if USE_ZOOM: Rz = rows_of(rail >= 0.5, za, P, ys); zs |= M.add('zoom', Rz, votes(Rz, P), odo)
                ze = float(za.Z[C.FY]); Ra = rows_of(rail >= 0.5, za, P, ys, row_m=1e9)                # the echo's own test: our piece before the echo and beyond it, in the echo's crop (no place on the line needed)
                wb = [(b_ - a_) / k for v, z, k, (a_, b_), _ in Ra if ze - E_BEFORE <= z < ze - 0.5 * ze * ze / P.F_TIMES_H]; wy = [(b_ - a_) / k for v, z, k, (a_, b_), _ in Ra if ze < z <= ze + E_BEYOND]
                if wb and wy:
                    if USE_ECHO == 2:                            # 'wide and going on': at least two rows on each side, our piece E_WIDE track widths wide around the echo and not cut beyond it (a body standing there cuts it)
                        vote = len(wb) >= 2 and len(wy) >= 2 and float(np.median(wb + wy)) >= E_WIDE * P.RAIL_BAND_W and min(wy) >= 0.9 * P.RAIL_BAND_W
                    else: vote = max(wy) >= E_WIDE * P.RAIL_BAND_W and max(wy) - float(np.median(wb)) >= E_GROW and float(np.median(wb)) < E_WIDE * P.RAIL_BAND_W
                    S['echo'].setdefault(tid, []).append(bool(vote)); S['elog'].append((f['index'], tid, round(ze, 1), round(float(np.median(wb)), 2), round(max(wy), 2), len(wb), len(wy), bool(vote)))
        except ImportError: pass
        out_ = set(); holes = [b['z_foot'] for b in getattr(p.blob, 'blobs', []) if 'tid' in b]; spd = p.ego.speed() if p.ego.ready() else 0.0
        for r in rows:
            if r['id'][0] != 'r': continue
            tid = int(r['id'][1:]); z = r['range_m'] + spd * P.FRAME_LATENCY_MS / 1000.0; src = set(S['inline'].get(tid, ()))
            if any(abs(h - z) <= max(5.0, 0.03 * z) for h in holes): src.add('hole')
            body = (USE_BODY == 1 or (USE_BODY == 2 and z <= BODY_Z)) and tid in getattr(V, '_body', {})                 # the order rule (variants/order9.py) gave this echo a body of the far crop in this picture: counts in the window, not for OBJ_KEEP
            H = S['hist'][tid] = (S['hist'].get(tid, []) + [bool(src) or body])[-OBJ_WIN:]; S['kept'][tid] = S['kept'].get(tid, 0) + bool(src)
            if body: src.add('body')
            S['seen'][tid] = S['seen'].get(tid, 0) + 1; obj = sum(H) >= OBJ_N or S['kept'][tid] >= OBJ_KEEP; c = M.at(now + r['range_m']) if USE_CELLS else None
            ev = S['echo'].get(tid, [])
            if c is None and USE_ECHO and sum(ev) >= E_NEED and sum(ev) >= E_SHARE * len(ev): c = int((now + r['range_m']) // CELL)
            r['_sw'] = [None if c is None else c * CELL, sorted(src), bool(obj), r['class'], r['confidence']]
            if c is not None and not obj: out_.add(tid)
            if switch and c is not None and not obj: r['class'] = 'switch'; r['confidence'] = min(r['confidence'], CAP)
        V._sw10_out = out_ if switch else set()                 # for variants/order9.py: echoes explained as a switch get no body in the next picture
        S['log'].append((f['index'], odo, sorted(c * CELL for c in seen | zs if c in M.cells()), sorted(c * CELL for c in seen), sorted(c * CELL for c in zs)))
        ms = dict(ms, switch10=round(1e3 * (time.perf_counter() - t0), 2)); return rows, ms
    V.frame, V.start = frame, start
