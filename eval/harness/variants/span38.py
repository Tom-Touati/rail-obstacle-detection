"""Night 2, switch spans (branch exp/switch-span): START and END of every switch on our own track, in track coordinates (odometer + range).
What a picture gives (profile): per row of our followed rail band, its range, the band's width in metres, and the gap to / width of the next piece of
rail mask on each side. What is kept (SpanMap): per CELL metres of line the resolution-weighted width ratio and the share of looks with a second band
closing in; spans are read from that accumulated profile, so they firm up as the train approaches. Every number: the head of SpanMap."""
import json, math, os

import numpy as np


def profile(view, P, step_m=0.5):
    """[[z, own width m, gap left m, width left m, gap right m, width right m], ...] far to near, one row per step_m of range at most"""
    out = []; last = None; rail = view.rail; W = rail.shape[1]
    for v in range(int(view.v_h) + 3, view.H):
        w = view.width[v]
        if not np.isfinite(w): continue
        z = P.F_TIMES_H / (v - view.v_h)
        if last is not None and last - z < step_m: continue
        last = z; k = z / P.F_PX; c = view.centre[v]; a = int(round(c - w / 2.0)); b = a + int(round(w)); row = rail[v]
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
