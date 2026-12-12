"""Step 7.4b: v29_s6x + clear-track memory (one crop per picture at our track's centre, size bins in turn, median of the last 40 per bin); a row is named only when its unusual score is above UTHR, and then its residual (clear-track direction projected out) is named with the class prompts."""
from variants.compose import Composite
from variants.veto import SWITCH, CROSS

UTHR = {'0': 0.0738, '1': 0.1096, '2': 0.167, '3': 0.1378, '4': 0.0449, '5': 0.0192}     # 90 % of DEV negatives' unusual score per bin (calib_eval, MEM=same, plain)


class Variant(Composite):
    name = 'v29_s7u'
    masks, track, veto, crossing, naming = 'band', True, 'clipm', True, dict(res=1.0, tau=0.5, avg=True, fast=True, every=3, extra_bg=SWITCH + CROSS, cmem='gate', u_thr=UTHR)

