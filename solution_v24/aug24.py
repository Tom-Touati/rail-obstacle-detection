"""v24: four camera ideas as weights / extra cells on the per-frame camera evidence of a radar-cued object.
Switches (env, 0/1): V24_STAB (shape stability), V24_STACK (motion-compensated stacking), V24_APP (known-object appearance),
V24_GOOD (good rail segment + EMA noise level). Pre-registration: eval/out/v24_prereg.md. All causal: only frames received so far.

A static ground object at camera range Z seen again in an earlier frame j (odometer difference d = odo_t - odo_j) stood at
Z_j = Z + d: foot row v_h(j) + F_FOOT / Z_j, height h Z / Z_j, same lateral offset from the rail-band centre of that frame
(the band centre absorbs yaw and roll; pitch is in the per-frame v_h).
"""
import json
import math
import os
import time
from collections import deque

import cv2
import numpy as np

import params as P
from camera import FrameView, _bg_lut, _person_lut
from goodseg import GoodSegment
from railprofile import RailProfile, _PI0

HERE = os.path.dirname(os.path.abspath(__file__))
FLAG = lambda n: os.environ.get(n, '0') == '1'
STAB, STACK, APP, GOOD = FLAG('V24_STAB'), FLAG('V24_STACK'), FLAG('V24_APP'), FLAG('V24_GOOD')

BUF = 9                          # frames kept
STAB_K = 5                       # previous frames compared (prereg S1)
STAB_WINDOW_MS = 2000
STAB_LN_H = 0.3                  # |ln(observed / predicted height)| allowed
STAB_LAT0, STAB_LAT_PER_M = 0.6, 0.0025   # lateral tolerance: 0.6 m + 0.25 m per 100 m
STAB_IOU = 0.25
STAB_MIN_AVAIL = 2
STAB_W_MAX_CUT = 0.5             # w_S = 1 - 0.5 A
STACK_N = int(os.environ.get('V24_STACK_N', '5'))
STACK_TAU_S = float(os.environ.get('V24_STACK_TAU', '0'))    # 0 = equal weights
STACK_MIN_FRAMES = 3
STACK_WINDOW_MS = 1500
STACK_BOX_W, STACK_BOX_H = 0.8, 1.1
APP_MIN_HP = 24
APP_CLIP, APP_W_FRAME, APP_W_CLASS = 1.0, 0.25, 0.5
GOOD_MARGIN, GOOD_W_BEYOND = 1.2, 0.5
NOISE_K, NOISE_FLOOR = 5.0, 0.5
W_FLOOR = 0.35

_THETA = {'thing': 0.3, 'person': 0.3}
_tp = os.path.join(HERE, 'stack_theta.json')
if os.path.isfile(_tp):
    _THETA.update(json.load(open(_tp, encoding='utf-8')))
if os.environ.get('V24_THETA'):
    _THETA.update(json.loads(os.environ['V24_THETA']))
_APP = None
_ap = os.path.join(HERE, 'appearance_llr.json')
if os.path.isfile(_ap):
    _APP = json.load(open(_ap, encoding='utf-8'))


def _crop24(mask, x0, y0, w, h):
    H, W = mask.shape
    x1, y1 = x0 + max(1, int(round(w))), y0 + max(1, int(round(h)))
    x0, y0 = int(round(x0)), int(round(y0))
    x0c, y0c, x1c, y1c = max(0, x0), max(0, y0), min(W, x1), min(H, y1)
    if x1c - x0c < 1 or y1c - y0c < 1:
        return None
    return cv2.resize(mask[y0c:y1c, x0c:x1c].astype(np.uint8), (24, 24), interpolation=cv2.INTER_NEAREST)


class Aug24:
    def __init__(self):
        self.buf = deque(maxlen=BUF)
        self.good = GoodSegment() if GOOD else None
        self.profile = RailProfile() if GOOD else None
        self.reach_good = float('inf')
        self.cost = {'stab': 0.0, 'stack': 0.0, 'app': 0.0, 'good': 0.0}   # seconds, summed over the run
        self.n_frames = 0
        if os.environ.get('V24_COST_FILE'):
            import atexit
            atexit.register(lambda: json.dump(dict(self.cost, n_frames=self.n_frames), open(os.environ['V24_COST_FILE'], 'w')))

    # ---- bookkeeping ----
    def begin_frame(self, view, t_ms):
        if GOOD and view is not None:
            t0 = time.perf_counter()
            self.reach_good = self.good.update(view, t_ms)
            self.profile.update(view, t_ms)
            self.cost['good'] += time.perf_counter() - t0
        self.n_frames += 1

    def push(self, view, odo, t_ms):
        """Call at the END of the frame (so the current frame is never its own past)."""
        if view is not None and (STAB or STACK):
            self.buf.append(dict(view=view, odo=odo, t=t_ms))

    def _past(self, odo, t_ms, n, window):
        out = []
        for rec in reversed(self.buf):
            if t_ms - rec['t'] > window or len(out) >= n:
                break
            out.append(rec)
        return out

    @staticmethod
    def _pred(rec, z, odo):
        Zj = z + (odo - rec['odo'])
        if Zj < 8.0:
            return None
        v = rec['view']
        vj = v.v_h + P.F_FOOT / Zj
        if vj >= v.H - 2 or vj <= v.v_h + 2:
            return None
        return Zj, vj, v

    # ---- idea 1 ----
    def stability(self, best, z, odo, t_ms):
        """Artifact score A in [0, 1] of the blob `best` (None if fewer than STAB_MIN_AVAIL comparable past frames)."""
        kind = best['kind']
        cur_mask = (_person_lut if kind == 'person' else ~_bg_lut)
        avail = cons = 0
        for rec in self._past(odo, t_ms, STAB_K, STAB_WINDOW_MS):
            pr = self._pred(rec, z, odo)
            if pr is None:
                continue
            Zj, vj, v = pr
            hj = best['h'] * z / Zj
            tol = FrameView.row_tol(Zj)
            avail += 1
            hit = None
            for c in v._components():
                if c['kind'] != kind or abs(c['v'] - vj) > tol:
                    continue
                if abs(math.log(max(c['h'], 1.0) / max(hj, 1.0))) > STAB_LN_H:
                    continue
                if abs(c['lat'] - best['lat']) > STAB_LAT0 + STAB_LAT_PER_M * Zj:
                    continue
                if hit is None or abs(c['v'] - vj) < abs(hit['v'] - vj):
                    hit = c
            if hit is None:
                continue
            # silhouette IoU of the aligned masks (24 x 24 grid)
            a = _crop24(cur_mask[self._labels_cur], best['x'], best['top'], best['w'], best['h'])
            b = _crop24(cur_mask[v.labels], hit['x'], hit['top'], hit['w'], hit['h'])
            if a is None or b is None:
                continue
            inter, uni = int((a & b).sum()), int((a | b).sum())
            if uni > 0 and inter / uni >= STAB_IOU:
                cons += 1
        if avail < STAB_MIN_AVAIL:
            return None, avail
        return 1.0 - cons / avail, avail

    # ---- idea 2 ----
    def stacked_fill(self, v0, u0, hp, z, odo, t_ms, cur_view):
        """(thing fill, person fill, n frames) of the expected person box, stacked over the current frame and the past ones."""
        recs = [dict(view=cur_view, odo=odo, t=t_ms)] + self._past(odo, t_ms, STACK_N - 1, STACK_WINDOW_MS)
        ft, fp, wsum, n = 0.0, 0.0, 0.0, 0
        for rec in recs:
            if rec['view'] is cur_view:
                Zj, vj, v, uj = z, v0, cur_view, u0
            else:
                pr = self._pred(rec, z, odo)
                if pr is None:
                    continue
                Zj, vj, v = pr
                uj = v.centre_at(vj)[0]
            hj = P.F_PX * P.PERSON_H_M / Zj
            x0, x1 = int(round(uj - 0.5 * STACK_BOX_W * hj)), int(round(uj + 0.5 * STACK_BOX_W * hj))
            y0, y1 = int(round(vj - STACK_BOX_H * hj)), int(round(vj + 0.05 * hj))
            x1, y1 = max(x1, x0 + 2), max(y1, y0 + 2)
            x0, y0, x1, y1 = max(0, x0), max(0, y0), min(v.labels.shape[1], x1), min(v.H, y1)
            if x1 <= x0 or y1 <= y0:
                continue
            lab = v.labels[y0:y1, x0:x1]
            w = math.exp(-(t_ms - rec['t']) / 1000.0 / STACK_TAU_S) if STACK_TAU_S > 0 else 1.0
            ft += w * float((~_bg_lut[lab]).mean()); fp += w * float(_person_lut[lab].mean()); wsum += w; n += 1
        if n < STACK_MIN_FRAMES:
            return None, None, n
        return ft / wsum, fp / wsum, n

    # ---- idea 3 ----
    @staticmethod
    def appearance(best, z):
        """llr(person vs non-person) of the blob's silhouette from the external Gaussian table, clipped; None if unresolved."""
        if _APP is None or best['h'] < APP_MIN_HP:
            return None
        h_m = best['h'] * best['Z'] / P.F_PX
        f = np.array([math.log(max(best['w'], 1.0) / best['h']), min(1.0, best['area'] / max(1.0, best['w'] * best['h'])), math.log(max(h_m, 0.2))])
        mp, sp, mn, sn = (np.array(_APP[k]) for k in ('mu_person', 'sd_person', 'mu_other', 'sd_other'))
        lp = -0.5 * (((f - mp) / sp) ** 2).sum() - np.log(sp).sum()
        ln = -0.5 * (((f - mn) / sn) ** 2).sum() - np.log(sn).sum()
        return float(max(-APP_CLIP, min(APP_CLIP, lp - ln)))

    # ---- everything for one radar object ----
    def annotate(self, cues, view, blobs, z, odo, t_ms):
        """Adds cues['w24'] (weight of the joint blob/gap llr), cues['stack_blob'], cues['app_llr'], cues['stab_A']."""
        cues['w24'] = 1.0
        best = max(blobs, key=lambda b: (b['person_frac'] >= 0.5, b['ratio']), default=None)
        w = 1.0
        if STAB and best is not None:
            t0 = time.perf_counter()
            self._labels_cur = view.labels
            A, n = self.stability(best, z, odo, t_ms)
            cues['stab_A'], cues['stab_n'] = A, n
            if A is not None:
                w *= 1.0 - STAB_W_MAX_CUT * A
            self.cost['stab'] += time.perf_counter() - t0
        if STACK and best is None and cues['hp'] < 60:
            t0 = time.perf_counter()
            ft, fp, n = self.stacked_fill(cues['v0'], cues['u0'], cues['hp'], z, odo, t_ms, view)
            cues['stack_fill'] = (None if ft is None else round(ft, 3), None if fp is None else round(fp, 3), n)
            if ft is not None:
                if fp >= _THETA['person']:
                    cues['stack_blob'] = 'person'
                elif ft >= _THETA['thing']:
                    cues['stack_blob'] = 'thing'
            self.cost['stack'] += time.perf_counter() - t0
        if GOOD and view is not None:
            t0 = time.perf_counter()
            if z > GOOD_MARGIN * self.reach_good:
                w *= GOOD_W_BEYOND
            k = self.profile.position(cues['hp'])
            pi, pi0 = float(self.profile.pi_hat[0, k]), float(_PI0[0, k])
            w *= max(NOISE_FLOOR, 1.0 / (1.0 + NOISE_K * max(0.0, pi - pi0)))
            cues['good_reach'] = None if math.isinf(self.reach_good) else round(self.reach_good, 1)
            cues['noise_pi'] = round(pi, 4)
            self.cost['good'] += time.perf_counter() - t0
        if APP and best is not None:
            t0 = time.perf_counter()
            a = self.appearance(best, z)
            if a is not None:
                cues['app_llr'] = a
            self.cost['app'] += time.perf_counter() - t0
        cues['w24'] = max(W_FLOOR, w) if w < 1.0 else 1.0
        return cues
