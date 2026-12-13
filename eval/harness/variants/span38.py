"""Night 2, switch spans (branch exp/switch-span): START and END of every switch on our own track, in track coordinates (odometer + range).
What a picture gives (profile): per row of our followed rail band, its range, the band's width in metres, and the gap to / width of the next piece of
rail mask on each side. What is kept (SpanMap): per CELL metres of line the resolution-weighted width ratio and the share of looks with a second band
closing in; spans are read from that accumulated profile, so they firm up as the train approaches. Every number: the head of SpanMap."""
import json, math, os

import numpy as np


def profile(view, P, step_m=0.5, neigh=True):
    """[[z, own width m, gap left m, width left m, gap right m, width right m], ...] far to near, one row per step_m of range at most"""
    out = []; last = None; rail = view.rail; W = rail.shape[1]
    for v in range(int(view.v_h) + 3, view.H):
        w = view.width[v]
        if not np.isfinite(w): continue
        z = P.F_TIMES_H / (v - view.v_h)
        if last is not None and last - z < step_m: continue
        last = z; k = z / P.F_PX; c = view.centre[v]; a = int(round(c - w / 2.0)); b = a + int(round(w)); row = rail[v]
        if not neigh: out.append([round(z, 1), round(w * k, 2)]); continue                                   # (the span map reads range and width only)
        gl = wl = gr = wr = -1.0
        i = a - 1
        while i >= 0 and not row[i]: i -= 1
        if i >= 0:
            j = i
            while j >= 0 and row[j]: j -= 1
            gl = (a - 1 - i) * k; wl = (i - j) * k
        i = b
        while i < W and not row[i]: i += 1
        if i < W:
            j = i
            while j < W and row[j]: j += 1
            gr = (i - b) * k; wr = (j - i) * k
        out.append([round(z, 1), round(w * k, 2), round(gl, 2), round(wl, 2), round(gr, 2), round(wr, 2), round(float(c), 1)])
    return out


class SpanMap:
    """The accumulated width profile of OUR rail band on the line, and the switch spans read from it.
      CELL 5 m          cells of line (all30's I_CELL)
      LAYERS            two range layers, 0-150 m and 150-400 m: the mask's edge adds a constant number of pixels, so the far band reads wider in metres
                        (ride 1.80 m near, 2.2 m far). In each layer a cell keeps its weighted mean width (weight 1 / range)
      nominal           per layer, the recording's OWN 30th percentile of its cells' mean widths, taken per cell of line so that a standing train does not
                        weigh in (R: robust while under 70 % of the line seen so far is switch); the solution's RAIL_BAND_W until N0 = 20 cells are known
      T 0.10            a cell is WIDE when its width ratio (layers joined by their weights) is at least 1.10. R: plain-track cells of the tuning recordings
                        stay within +-0.04 of their nominal; a rail leaving at 1 in 9 to 1 in 14 adds 0.17 m (10 %) within 1.5-2.5 m of the blade tips
      T_FAR 0.20        the same for a cell seen only beyond 150 m so far (R: twice T; a far row is 2-4 px of width per 10 %)
      N_MIN 6           looks a cell needs
      GAP 15 m, MIN 10 m   wide runs closer than GAP are one span (the narrow stretch between blades and frog); a span is at least 2 cells (R: a turnout is 25-60 m)
    A span is [s0, s1] on the line; 'points' = the end with the lower width (the band tapers to the blade tips and jumps where the two tracks part)."""
    EDGES = (150.0, 400.0)

    def __init__(self, W0=1.70, CELL=5.0, T=0.10, N_MIN=6, GAP=15.0, MIN=10.0, N0=20, PCT=30.0, T_FAR=0.20):
        self.T_FAR = T_FAR; self.W0, self.CELL, self.T, self.N_MIN, self.GAP, self.MIN, self.N0, self.PCT = W0, CELL, T, N_MIN, GAP, MIN, N0, PCT
        self.S = [{}, {}]; self.N = [{}, {}]; self.C = {}; self.Cn = {}; self.nom = [W0, W0]; self.k = 0; self._sp = None

    def update(self, prof, odo):
        self.k += 1; self._sp = None
        for z, w, *_ in prof:
            if z >= self.EDGES[1] or w <= 0.3: continue
            b = 0 if z < self.EDGES[0] else 1; q = int((odo + z) // self.CELL); wt = 1.0 / max(z, 20.0)
            self.S[b][q] = self.S[b].get(q, 0.0) + wt * w; self.N[b][q] = self.N[b].get(q, 0.0) + wt; self.C[q] = self.C.get(q, 0) + 1
            if b == 0: self.Cn[q] = self.Cn.get(q, 0) + 1
        if self.k % 5 == 0:
            for b in (0, 1):
                m = [self.S[b][q] / self.N[b][q] for q in self.S[b] if self.C[q] >= self.N_MIN]
                if len(m) >= self.N0: self.nom[b] = float(np.percentile(m, self.PCT))

    def ratio(self, q):
        if self.C.get(q, 0) < self.N_MIN: return None
        if self.Cn.get(q, 0) >= self.N_MIN: return self.S[0][q] / self.N[0][q] / self.nom[0]      # a cell with enough near looks is judged by them alone
        n = sum(self.N[b].get(q, 0.0) for b in (0, 1)); return sum(self.S[b].get(q, 0.0) / self.nom[b] for b in (0, 1)) / n

    def spans(self):
        if self._sp is not None: return self._sp
        R = {q: self.ratio(q) for q in self.C}; wide = sorted(q for q, r in R.items() if r is not None and r >= 1.0 + (self.T if self.Cn.get(q, 0) >= self.N_MIN else self.T_FAR)); out = []
        for q in wide:
            if out and (q - out[-1][1]) * self.CELL <= self.GAP + self.CELL: out[-1][1] = q
            else: out.append([q, q])
        res = []
        for a, b in out:
            if (b - a + 1) * self.CELL < self.MIN: continue
            res.append(dict(near=bool(any(self.Cn.get(q, 0) >= self.N_MIN for q in range(a, b + 1))), s0=a * self.CELL, s1=(b + 1) * self.CELL, peak=round(max(R[q] for q in range(a, b + 1) if R.get(q)), 2), points='s0' if R[a] <= R[b] else 's1'))
        self._sp = res; return res

    def inside(self, s, before=0.0, beyond=0.0):
        return next((sp for sp in self.spans() if sp['s0'] - before <= s <= sp['s1'] + beyond), None)
