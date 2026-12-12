"""Step 8.2: v29_s8n + the ring only where the system knows the thing's extent: a row with a hole is NAMED from a second crop with a thin red ellipse fitted around its hole; confidences still come from the plain crop (identical to v29_s8n), rows without a hole (radar echoes) are untouched."""
from variants.compose import Composite
from variants.veto import SWITCH, CROSS


class Variant(Composite):
    name = 'v29_s8r'
    masks, track, veto, crossing, naming = 'band', True, 'clipm', True, dict(res=1.0, tau=0.5, avg=True, fast=True, every=3, extra_bg=SWITCH + CROSS, cmem='score', hl=dict(kind='ell', ctx=1, name_only=True))
    conf7 = dict(table='out/llr_clean8.json', clear=0.6, kappa=0.5)
