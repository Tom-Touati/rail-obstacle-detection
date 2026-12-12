"""Step 8.2: v29_s8e + a region proposal for rows without a hole (radar echoes): the ring goes around the pixels of the band stretch the segmenter is least sure are rail (region.region_dip). v29_s8e = v29_s8n + a thin red ellipse fitted around the region on our rails, on today's crop (offline the best view on DEV). Scores not normalised. LLR tables refitted for this view."""
from variants.compose import Composite
from variants.veto import SWITCH, CROSS


class Variant(Composite):
    name = 'v29_s8p'
    masks, track, veto, crossing, naming = 'band', True, 'clipm', True, dict(res=1.0, tau=0.5, avg=True, fast=True, every=3, extra_bg=SWITCH + CROSS, cmem='score', hl=dict(kind='ell', ctx=1, prop=True))
    conf7 = dict(table='out/llr8_ell1.json', clear=0.6, kappa=0.5)
