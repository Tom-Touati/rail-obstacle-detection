"""N30: slope of the line ahead from the width of the rail band, added up per place on the line. Switch N30_SLOPE=1 (default 0 = v25).

Each row of the followed rail band gives a distance (known width) and, with the gravity horizon, the height of the bed there. Heights are averaged per
5 m of line over all frames so far. Rows that a body covers or a switch widens are left out; the curve runs on straight across them. The result is a
correction, per distance, of the reference horizon (image rotation of N23, level from the INS), limited in size and speed; without support it goes back to 0.
Values: eval/out/n30_plan.md (frozen before the first run). Causal."""
import math
import os
from collections import deque

import cv2
import numpy as np

import align25 as A25
import params as P
from camera import _bg_lut

ON = os.environ.get('N30_SLOPE', '0') == '1'
F, f = P.F_FOOT, P.F_PX
BAND_M, BAND_C = P.RAIL_BAND_W, 8.2                   # width of the band: f * 1.70 / Z + 8.2 px
TILT0 = 343.5                                         # row of a horizontal ray at INS pitch 0 (hour 7: ride frames 0-449)
LEVEL_N, BIN, MIN_N = 50, 5.0, 5                      # frames of the level mean; m; frames before a place counts
Z0, Z1, REACH, FADE = 60.0, 430.0, 400.0, 700.0
COVER_ROWS, NEAR_ROWS, LO, HI, WIDER, GATE = 3, 31, 0.8, 1.25, 1.15, 12.0
MAX_CORR, STEP, RUN_ON = 10.0, 0.2, 50.0
ZG = np.arange(60.0, 401.0, 20.0)


class BandSlope:
    def __init__(self):
        n = 1200; self.num, self.den, self.cnt = np.zeros(n), np.zeros(n), np.zeros(n, int)
        self.th, self.prev, self.last = 0.0, None, None; self.lev_ins, self.lev_g = deque(maxlen=LEVEL_N), deque(maxlen=LEVEL_N); self.corr = np.full(len(ZG), np.nan); self.base = P.V_H; self.used = None

    def horizon_row(self, Z=150.0):
        """horizon row of the frame last given to update(), for things Z metres ahead (foot row = this + F_FOOT / Z)"""
        Z = float(Z); c = np.nan_to_num(self.corr)
        return float(self.base + np.interp(Z, ZG, c) * min(1.0, max(0.0, (FADE - Z) / (FADE - REACH))))

    def update(self, view, odo, alt, pitch, v_ins, gray=None, dy=None):
        if dy is None:                                # image rotation since the last frame (N23)
            dy = 0.0
            if self.prev is not None:
                p, q = A25.track(gray, self.prev, A25.detect(gray)); r = A25.rotation(p, q, A25.foe(0.0), iters=120); dy = float(r[0][1]) if r is not None else v_ins - self.last
            self.prev = gray
        self.th += dy; self.last = v_ins
        self.lev_ins.append(v_ins - self.th); self.lev_g.append(f * math.radians(pitch) - self.th)
        self.base = self.th + float(np.mean(self.lev_ins)); grav = self.th + float(np.mean(self.lev_g)) + TILT0
        v, Z, why = self.rows(view); self.used = (v, Z, why); ok = why == 0
        if ok.any():
            v, Z = v[ok], Z[ok]; h = alt - (v - F / Z - grav) * Z / f; b = ((odo + Z) / BIN).astype(int); w = 1 / Z ** 2; m = (b >= 0) & (b < len(self.den))
            np.add.at(self.num, b[m], w[m] * h[m]); np.add.at(self.den, b[m], w[m]); self.cnt[np.unique(b[m])] += 1
        self.correct(odo, alt, grav)

    def rows(self, view):
        """-> rows of the band, their distance from the width, and why a row is left out (0 = used, 1 covered, 2 width unlike its neighbours, 3 widened, 4 too far off, 5 distance)"""
        W = view.width; v = np.where(np.isfinite(W) & (np.arange(view.H) > self.base + 5))[0]; w = W[v].astype(float); Z = f * BAND_M / np.maximum(w - BAND_C, 1.0); why = np.zeros(len(v), int)
        if not len(v):
            return v, Z, why
        why[(Z < Z0) | (Z > Z1)] = 5; why[np.abs(v - F / Z - self.base) > GATE] = 4
        why[view.corridor_px[v] > WIDER * w] = 3
        q = np.full(view.H, np.nan); q[v] = (w - BAND_C) / (v - self.base); h = NEAR_ROWS // 2
        med = np.array([np.nanmedian(q[max(0, x - h):x + h + 1]) for x in v]); s = q[v] / med; why[(s < LO) | (s > HI)] = 2
        half = np.maximum(w, BAND_M * f / F * (v - self.base) + BAND_C); c = view.centre[v]; body = ~_bg_lut[view.labels]; hit = np.zeros(view.H, bool)
        for x, a, b in zip(v, (c - half).astype(int), (c + half).astype(int) + 1):
            hit[x] = body[x, max(0, a):b].any()
        hit = np.convolve(hit, np.ones(2 * COVER_ROWS + 1), 'same') > 0; why[hit[v]] = 1
        return v, Z, why

    def correct(self, odo, alt, grav):
        k = np.where(self.cnt >= MIN_N)[0]; goal = np.full(len(ZG), np.nan)
        if len(k) >= 5:
            g = np.arange(k[0], k[-1] + 1); hh = np.interp(g, k, self.num[k] / self.den[k]); hh = np.convolve(np.pad(hh, 4, 'edge'), np.ones(9) / 9, 'valid'); s = (g + .5) * BIN
            n = min(len(s), 10); sl = np.polyfit(s[-n:], hh[-n:], 1)[0]; x = odo + ZG; y = np.where(x <= s[-1], np.interp(x, s, hh), hh[-1] + sl * (x - s[-1])); on = (x >= s[0]) & (x <= s[-1] + RUN_ON)
            goal[on] = (grav - f * (y - alt) / ZG - self.base)[on]
        goal = np.clip(goal, -MAX_CORR, MAX_CORR); new = np.isnan(self.corr) & np.isfinite(goal); self.corr[new] = goal[new]; old = np.isfinite(self.corr)
        self.corr[old] += np.clip(np.nan_to_num(goal[old]) - self.corr[old], -STEP, STEP)
