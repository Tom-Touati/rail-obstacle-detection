"""Step 7.5: v29_s6x + new confidence (variants/conf7.py): v29's log-odds + 0.5 x (size-binned LLR of CLIP's object score + of the unusual score), tables out/llr_plain.json from DEV crops; CLIP cannot lower a row v29 already holds at 0.6 or more; unnamed non-person rows are 'unknown obstacle'."""
from variants.compose import Composite
from variants.veto import SWITCH, CROSS

UTHR = {'0': 0.0738, '1': 0.1096, '2': 0.167, '3': 0.1378, '4': 0.0449, '5': 0.0192}     # 90 % of DEV negatives' unusual score per bin (calib_eval, MEM=same, plain)


class Variant(Composite):
    name = 'v29_s7c'
    masks, track, veto, crossing, naming = 'band', True, 'clipm', True, dict(res=1.0, tau=0.5, avg=True, fast=True, every=3, extra_bg=SWITCH + CROSS, cmem='score')
    conf7 = dict(table='out/llr_plain.json', clear=0.6, kappa=0.5)
