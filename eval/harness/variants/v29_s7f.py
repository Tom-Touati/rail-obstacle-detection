"""Step 7.3: v29_s6x + early averaging: CLIP embeddings averaged from 4 px per metre (was 8); a name below 8 px only if p >= 0.8."""
from variants.compose import Composite
from variants.veto import SWITCH, CROSS

UTHR = {'0': 0.0738, '1': 0.1096, '2': 0.167, '3': 0.1378, '4': 0.0449, '5': 0.0192}     # 90 % of DEV negatives' unusual score per bin (calib_eval, MEM=same, plain)


class Variant(Composite):
    name = 'v29_s7f'
    masks, track, veto, crossing, naming = 'band', True, 'clipm', True, dict(res=1.0, tau=0.5, avg=True, fast=True, every=3, extra_bg=SWITCH + CROSS, min_px=4, early_tau=0.8)

