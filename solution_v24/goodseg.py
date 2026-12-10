"""v24 idea 4: the well-perceived stretch of rail ("good segment") and exponential moving statistics of the rail mask.
Separate module (no dependence on the other v24 ideas) so it can be combined with other rail-segment work later.

Per frame and per position k of the fixed 24-position profile (railprofile.HP_K, position = pixel size of a 1.7 m person,
range Z_k = F_PX * 1.7 / hp_k): the share of followed band rows in a row window around the ground row of Z_k, the mean rail-mask
confidence at the band centre, and the band-width ratio to the expected width. Their exponential moving mean (tau 3 s, as
railprofile) is kept. The good segment runs from the nearest position outward while the moving statistics are good
(valid share >= GOOD_VALID, confidence >= GOOD_CONF, width ratio in GOOD_W) and ends at the first position that fails GOOD_FAILS
times in a row; reach_good is the range of the last good position. Positions nearer than the image bottom row are good by
definition (nothing to see). Constants are a priori (DECISIONS #58), none fitted on labelled positions.
"""
import math

import numpy as np

import params as P
from railprofile import HP_K, N_POS

TAU_S = 3.0
GOOD_VALID, GOOD_CONF, GOOD_W, GOOD_FAILS = 0.9, 128.0 / 255.0, (0.8, 1.25), 2
Z_K = P.F_PX * P.PERSON_H_M / HP_K


class GoodSegment:
    def __init__(self, tau_s=TAU_S):
        self.tau = tau_s
        self.mu = None                       # (3, N_POS): valid share, confidence, width ratio
        self.var = None
        self.t_prev = None
        self.reach_good = float('inf')

    def _frame_stats(self, view):
        st = np.full((3, N_POS), np.nan)
        for k in range(N_POS):
            v0 = view.v_h + P.F_FOOT / Z_K[k]
            if v0 >= view.H - 1:
                continue                      # nearer than the image: not observable, treated as good
            half = max(1, int(round(0.1 * (v0 - view.v_h))))
            a, b = int(max(view.v_h + 2, v0 - half)), int(min(view.H, v0 + half + 1))
            if b <= a:
                continue
            c = view.centre[a:b]; w = view.width[a:b]
            ok = np.isfinite(c)
            st[0, k] = ok.mean()
            if ok.any():
                rows = np.arange(a, b)[ok]
                cols = np.clip(np.round(c[ok]).astype(int), 0, view.rail_raw.shape[1] - 1)
                st[1, k] = float(view.rail_raw[rows, cols].mean()) / 255.0
                exp_w = P.RAIL_BAND_W * (v0 - view.v_h) / P.CAM_H
                st[2, k] = float(np.median(w[ok])) / max(exp_w, 1e-6)
            else:
                st[1, k] = 0.0; st[2, k] = 0.0
        return st

    def update(self, view, t_ms):
        st = self._frame_stats(view)
        obs = np.isfinite(st)
        if self.mu is None or self.t_prev is None:
            self.mu = np.where(obs, st, np.nan); self.var = np.zeros_like(st)
        else:
            a = 1.0 - math.exp(-min(max(0.0, (t_ms - self.t_prev) / 1000.0), 10.0) / self.tau)
            first = obs & ~np.isfinite(self.mu)
            d = np.where(obs, st - np.where(np.isfinite(self.mu), self.mu, st), 0.0)
            self.mu = np.where(first, st, np.where(obs, self.mu + a * d, self.mu))
            self.var = np.where(obs, (1 - a) * (self.var + a * d * d), self.var)
        self.t_prev = t_ms
        good = np.ones(N_POS, bool)
        m = self.mu
        for k in range(N_POS):
            if np.isfinite(m[0, k]):
                good[k] = bool(m[0, k] >= GOOD_VALID and m[1, k] >= GOOD_CONF and GOOD_W[0] <= m[2, k] <= GOOD_W[1])
        reach, fails = float('inf'), 0
        order = np.argsort(Z_K)               # nearest first
        last_ok = None
        for k in order:
            if good[k]:
                fails = 0; last_ok = k
            else:
                fails += 1
                if fails >= GOOD_FAILS:
                    reach = float(Z_K[last_ok]) if last_ok is not None else 0.0
                    break
        self.reach_good = reach
        return reach

    def noise_sd(self):
        """Per-place noise level of the width ratio (sd of the moving statistic), for reporting."""
        return None if self.var is None else np.sqrt(self.var[2])
