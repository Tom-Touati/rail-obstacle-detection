"""Step 8.1 check: v29_s8n with clear = 0.61, so that CLIP's evidence (clean tables) may also lower a camera-only hole row (v29 holds those at exactly 0.60, e.g. the switch motor cover)."""
from variants.compose import Composite
from variants.veto import SWITCH, CROSS


class Variant(Composite):
    name = 'v29_s8c'
    masks, track, veto, crossing, naming = 'band', True, 'clipm', True, dict(res=1.0, tau=0.5, avg=True, fast=True, every=3, extra_bg=SWITCH + CROSS, cmem='score')
    conf7 = dict(table='out/llr_clean8.json', clear=0.61, kappa=0.5)
