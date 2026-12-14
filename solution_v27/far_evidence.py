"""Graded far-crop evidence (N6). Input: v25's crop score (person probability averaged over the person box, best place in the gate). Output: log-odds to add for "a person stands here".
    from far_evidence import FarEvidence
    ev = FarEvidence()                       # reads far_llr.json beside this file
    ev(score, Z)                             # one crop;  ev(score, Z, frames=3) for v25's mean of 3 aligned crops
    ev.strong(score, frames=1)               # above the strong level (see eval/out/n6n7_results.md: it misses the N6 pass rule)
Use it like v25's term: drawn anew each frame, NOT summed over frames (neighbouring frames see the same thing). floor = 0 keeps the weak side silent: "nothing seen" is only evidence where
the network could have seen a person (N8), which this curve does not know. cap = 2.0 is v25's own limit for one term (kept, not tuned); cap=None gives the full fitted value (up to about 5)."""
import json
import math
import os

import numpy as np


class FarEvidence:
    def __init__(self, path=None):
        self.t = json.load(open(path or os.path.join(os.path.dirname(os.path.abspath(__file__)), 'far_llr.json'), encoding='utf-8'))['curves']

    def __call__(self, score, Z, frames=1, floor=0.0, cap=2.0):
        c = self.t[str(3 if frames >= 3 else 1)]['near' if Z < 450 else 'far']; v = float(np.interp(math.log(max(score, 1e-9)), c['ln_score'], c['llr']))
        return max(floor, v if cap is None else min(cap, v))

    def strong(self, score, frames=1):
        return score > self.t[str(3 if frames >= 3 else 1)]['threshold']


if __name__ == '__main__':                   # self-check: monotone, silent on an empty crop, strong on a clear person
    e = FarEvidence(); s = np.geomspace(1e-6, 1, 200)
    for n in (1, 3):
        for z in (300, 600):
            v = [e(x, z, n) for x in s]; assert all(b >= a for a, b in zip(v, v[1:])) and v[0] == 0 and v[-1] == 2; print(n, z, [(x, round(e(x, z, n), 2)) for x in (.001, .003, .01, .03, .05, .1, .3)])
