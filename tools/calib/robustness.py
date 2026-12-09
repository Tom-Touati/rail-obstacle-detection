#!/usr/bin/env python3
"""Sensitivity of the rail-plane F (fit_fh_joint.py at the fitted roll) to the fit settings and data subsets.

    python tools/calib/robustness.py [roll_deg]   -> out/robustness.json
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fit_fh_joint as J  # noqa: E402

ROLL = float(sys.argv[1]) if len(sys.argv) > 1 else 1.0
base_load = J.load


def run(name, clip=2.0, amin=25.0, dvh=0.0, k=None, tmin=None, tmax=None, amax=None):
    def load():
        m, pairs, u_vp, v_h = base_load()
        keep = np.ones(len(m), bool)
        p = pairs[m[:, 0].astype(int)]
        if k is not None:
            keep &= p[:, 3] == k
        if tmin is not None:
            keep &= (p[:, 4] - pairs[:, 4].min()) / 1000 >= tmin
        if tmax is not None:
            keep &= (p[:, 4] - pairs[:, 4].min()) / 1000 < tmax
        if amax is not None:
            keep &= m[:, 2] - (v_h + dvh) < amax
        return m[keep], pairs, u_vp, v_h + dvh
    J.load, J.CLIP, J.AMIN = load, clip, amin
    o = J.main(ROLL, save=False)
    row = {'name': name, 'left': o['rail_left']['F'], 'right': o['rail_right']['F'], 'both': o['rail_both']['F'],
           'both_sd': o['rail_both']['sd'], 'four_foot': o['four_foot']['F']}
    print(f"{name:28s} rails {row['left']:7.0f} {row['right']:7.0f}  both {row['both']:7.0f} +- {row['both_sd']:3.0f}"
          f"   four-foot {row['four_foot']:7.0f}", flush=True)
    return row


def main():
    rows = [run('baseline'), run('clip 1.0 px', clip=1.0), run('clip 4.0 px', clip=4.0),
            run('a > 60 px (Z < ~175 m)', amin=60), run('a < 150 px (Z > ~70 m)', amax=150),
            run('v_h - 3 px', dvh=-3), run('v_h + 3 px', dvh=3),
            run('gap k=1', k=1), run('gap k=2', k=2), run('gap k=3', k=3),
            run('first half of ride', tmax=75), run('second half of ride', tmin=75)]
    json.dump({'roll_deg': ROLL, 'rows': rows}, open(os.path.join(HERE, 'out', 'robustness.json'), 'w'), indent=1)


if __name__ == '__main__':
    import contextlib, io
    main()
