"""Step 7.5, kept: v29_s7c + the class confidence mapped through the DEV class curve (out/llr_plain_v2.json: same LLR tables as llr_plain.json
plus 'class_curve'). Row confidences and classes are those of v29_s7c; only class_conf changes."""
from variants.compose import Composite
from variants.veto import SWITCH, CROSS


class Variant(Composite):
    name = 'v29_s7k'
    masks, track, veto, crossing, naming = 'band', True, 'clipm', True, dict(res=1.0, tau=0.5, avg=True, fast=True, every=3, extra_bg=SWITCH + CROSS, cmem='score')
    conf7 = dict(table='out/llr_plain_v2.json', clear=0.6, kappa=0.5)
