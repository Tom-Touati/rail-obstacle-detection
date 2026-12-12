"""Step 8: v29_s8r (clean tables, ring from the hole for naming) + the fork-zone furniture rule of v29_s8f (veto mode clipmf)."""
from variants.compose import Composite
from variants.veto import SWITCH, CROSS


class Variant(Composite):
    name = 'v29_s8rf'
    masks, track, veto, crossing, naming = 'band', True, 'clipmf', True, dict(res=1.0, tau=0.5, avg=True, fast=True, every=3, extra_bg=SWITCH + CROSS, cmem='score', hl=dict(kind='ell', ctx=1, name_only=True))
    forks = True
    conf7 = dict(table='out/llr_clean8.json', clear=0.6, kappa=0.5)
