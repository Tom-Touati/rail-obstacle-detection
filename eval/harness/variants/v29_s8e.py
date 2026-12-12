"""Step 8.2, the one fair row for the red ring: v29_s8n + a thin red ellipse fitted around the region on our rails, on today's crop (offline the best view on DEV). Scores not normalised. LLR tables refitted for this view."""
from variants.compose import Composite
from variants.veto import SWITCH, CROSS


class Variant(Composite):
    name = 'v29_s8e'
    masks, track, veto, crossing, naming = 'band', True, 'clipm', True, dict(res=1.0, tau=0.5, avg=True, fast=True, every=3, extra_bg=SWITCH + CROSS, cmem='score', hl=dict(kind='ell', ctx=1))
    conf7 = dict(table='out/llr8_ell1.json', clear=0.6, kappa=0.5)
