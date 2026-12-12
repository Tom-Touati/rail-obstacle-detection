"""Step 8.5: v29_s8h + (a) a name is shown only when the head says 'thing' (score >= 0), (b) CLIP's evidence may also lower a camera-only hole row (clear = 0.61: v29 holds those at exactly 0.60; radar-confirmed rows stay protected)."""
from variants.compose import Composite
from variants.veto import SWITCH, CROSS


class Variant(Composite):
    name = 'v29_s8g'
    masks, track, veto, crossing, naming = 'band', True, 'clipm', True, dict(res=1.0, tau=0.5, avg=True, fast=True, every=3, extra_bg=SWITCH + CROSS, cmem='score', head='out/head8.json', gate=0.0)
    conf7 = dict(table='out/llr8_head.json', clear=0.61, kappa=0.5)
