"""Step 8.2: v29_s8n + blur outside our band and the region (FGVP), crop 2 x today's. Scores not normalised (offline, normalising lowered the right names in every view). LLR tables refitted for this view."""
from variants.compose import Composite
from variants.veto import SWITCH, CROSS


class Variant(Composite):
    name = 'v29_s8b'
    masks, track, veto, crossing, naming = 'band', True, 'clipm', True, dict(res=1.0, tau=0.5, avg=True, fast=True, every=3, extra_bg=SWITCH + CROSS, cmem='score', hl=dict(kind='blur', ctx=2))
    conf7 = dict(table='out/llr8_blur2.json', clear=0.6, kappa=0.5)
