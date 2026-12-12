"""Step 9: 'person' from evidence fused over cues and pictures, instead of the 14-row rule alone (the user's direction).
For every row that is not yet 'person' (radar rows and hole rows; its distance is known, so a person's size in rows there is known):
  seg    person-labelled pixels of the segmenter (Mapillary person / rider classes, any size) in the place a person would stand at the
         row's distance: +-CORR m across our track's centre, from TOL rows below the foot row to 2 m above it. A connected piece counts when
         its height is between LO (LO_NEAR where a person is NEAR = 28 rows or more) and HI of a 1.75 m person's rows there (far labels cover only part of the body: 4-6 rows where 17-20 are
         nominal) and its lowest row is not below the foot row + TOL. Per picture +HIT if such a piece is there; -MISS if not, but only where a
         person would be at least 14 rows high (below that the label is not expected, so its absence says nothing); forgetting
         sum over the row's life (the solution's own CAM_FORGET), as the solution's person_lo does above 14 rows. One piece counts for one row
         only: the row whose foot row it fits best (v25's rule A6), so that a person standing behind a switch echo is not credited to it.
  clip   the person-prompt ensemble (variants/words8.PERSON_AB + 'person' of the class list, summed in one softmax with the other classes
         and the background prompts) on the row's frame-averaged embedding that naming.py already computes (rows from 8 px per metre):
         +C_HIT while the summed person probability is at least 0.5, -C_MISS below (not summed over pictures: the embedding is the average)
  upright (optional, layer9.py) a streak of the track layer that starts at the row's distance
  S      = seg sum + clip term (+ upright term). 'person' when S > LEVEL (2.0 = the solution's own person_lo rule).
  conf   log-odds + KAPPA * min(max(S, 0), CAP): a person on the track is also a reason to alarm (as v25's far-crop term).
Every row carries _p9 = [S, seg sum, hit, clip person probability or None, piece height / nominal] so that LEVEL can be swept afterwards.
HIT / MISS / LEVEL are the solution's own (+1 per labelled picture, class from 2.0); nothing here was fitted to the ride's workers."""
import math, sys

import cv2
import numpy as np

NEAR, LO_NEAR, TIE = 28.0, 0.6, 2.0       # from 28 rows (twice the solution's 14-row limit) the label must cover most of a person: a low thing with a few person pixels (motor cover, turnout) is none
CORR, TOL, LO, HI, HIT, MISS, C_HIT, C_MISS, KAPPA, CAP = 1.6, 4.0, 0.2, 1.3, 1.0, 0.15, 1.75, 0.6, 0.5, 4.0


def install(V, level=2.0, seg=True, clip=False, conf=True):
    f0, s0 = V.frame, V.start; st = {}; lg = lambda p: math.log(max(p, 1e-4) / max(1 - p, 1e-4)); TP = [None]

    def start(pk): s0(pk); st.clear()

    def person_p(a):
        N = V.namer
        if TP[0] is None:
            from variants.words8 import PERSON_AB
            from variants.naming import vec
            t = N.t
            with t.no_grad(): e = N.m.get_text_features(**N.proc(text=PERSON_AB, return_tensors='pt', padding=True).to(N.dev))
            TP[0] = t.nn.functional.normalize(vec(e).float(), dim=-1).cpu().numpy()
        L = 100 * np.concatenate([TP[0] @ a, N.T @ a]); p = np.exp(L - L.max()); p /= p.sum(); return float(p[:len(TP[0]) + 1].sum())

    def frame(f):
        rows, ms = f0(f); p = V.p; P = V.P; ax = getattr(getattr(p, 'blob', None), 'ax', None); lab = f.get('labels')
        if ax is None or lab is None: return rows, ms
        lut = sys.modules['camera']._person_lut; vh = ax.v_h; spd = p.ego.speed() if p.ego.ready() else 0.0; H, W = lab.shape; live = set(); geo = {}; own = {}
        n, _, cs, cen = cv2.connectedComponentsWithStats(lut[lab].astype(np.uint8), connectivity=8) if seg else (1, None, None, None)      # the person-labelled pieces of the picture
        for r in rows:
            z = max(r['range_m'] + spd * P.FRAME_LATENCY_MS / 1000.0, 1.0); s = P.F_PX / z; v = vh + P.F_FOOT / z; live.add(r['id'])
            if v >= H - 1 or v <= vh + 1: continue
            u = float(ax.u[int(np.clip(v, 0, ax.H - 1))]); hp = 1.75 * s; tol = max(TOL, 0.03 * P.F_FOOT / z); geo[r['id']] = (s, v, hp); fits = []
            for k in range(1, n):
                h = cs[k, cv2.CC_STAT_HEIGHT]; bot = cs[k, cv2.CC_STAT_TOP] + h - 1
                if abs(cen[k][0] - u) <= max(CORR * s, 6) and v - 2.0 * s - tol <= cs[k, cv2.CC_STAT_TOP] and bot <= v + tol and (LO if hp < NEAR else LO_NEAR) * hp <= h <= HI * hp + 2: fits.append((k, abs(bot - v), float(h / hp)))
            for k, d, rel in fits:                           # one piece counts for one row: the row whose foot row it fits best (a person 50 m behind a switch echo is not at the switch)
                own.setdefault(k, []).append((r['id'], d, rel))
        got = {}
        for c in own.values():
            best = min(d for _, d, _ in c)
            for rid, d, rel in c:
                if d <= best + TIE: got[rid] = max(got.get(rid, 0.0), rel)      # two rows whose foot rows differ by less than TIE rows share the piece (two persons standing close)
        for r in rows:
            if r['id'] not in geo: continue
            s, v, hp = geo[r['id']]; q = st.setdefault(r['id'], dict(seg=0.0)); rel = got.get(r['id'], 0.0); hit = rel > 0
            if seg: q['seg'] = P.CAM_FORGET * q['seg'] + (HIT if hit else -MISS if hp >= P.MIN_PERSON_PX_FOR_ID else 0.0); q['seg'] = max(-2.0, min(6.0, q['seg']))
            pc = None; S = q['seg']
            if clip and getattr(V, 'namer', None) is not None:
                m = V.namer.mem.get(r['id'])
                if m is not None and m.get('e') is not None: pc = person_p(m['e'] / np.linalg.norm(m['e'])); S += C_HIT if pc >= 0.5 else -C_MISS
            r['_p9'] = [round(S, 3), round(q['seg'], 3), bool(hit), None if pc is None else round(pc, 3), round(rel, 2)]
            if r['class'] == 'person' and not r.get('_cp'): continue                    # the segmenter's own person (14 rows and more) stays as it is
            if conf and S > 0:
                r['confidence'] = round(1 / (1 + math.exp(-(lg(float(r['confidence'])) + KAPPA * min(S, CAP)))), 3)
            if S > level and r['class'] != 'infrastructure': r['class'] = 'person'; r['_cp'] = True
        for k in [k for k in st if k not in live]:
            st[k]['gone'] = st[k].get('gone', 0) + 1
            if st[k]['gone'] > 25: del st[k]
        return rows, ms
    V.frame, V.start = frame, start
