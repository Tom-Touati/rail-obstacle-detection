"""Step 7.4c: v29_s7u + side-rail memory (crops 2 m beside our track's centre, mean of the last 3 per bin) also projected out."""
from variants.compose import Composite
from variants.veto import SWITCH, CROSS

UTHR = {'0': 0.0738, '1': 0.1096, '2': 0.167, '3': 0.1378, '4': 0.0449, '5': 0.0192}     # 90 % of DEV negatives' unusual score per bin (calib_eval, MEM=same, plain)


class Variant(Composite):
    name = 'v29_s7w'
    masks, track, veto, crossing, naming = 'band', True, 'clipm', True, dict(res=1.0, tau=0.5, avg=True, fast=True, every=3, extra_bg=SWITCH + CROSS, cmem='gate_sw', u_thr=UTHR)

