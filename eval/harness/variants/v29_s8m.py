"""Step 8.2: v29_s8n + masked class-token attention: the crop is 2 x today's (context), and in CLIP's last block the class token attends only to the patches of the region on our rails (the hole, or the band's stretch for a radar row). Scores not normalised (offline, normalising lowered the right names in every view). LLR tables refitted for this view."""
from variants.compose import Composite
from variants.veto import SWITCH, CROSS


class Variant(Composite):
    name = 'v29_s8m'
    masks, track, veto, crossing, naming = 'band', True, 'clipm', True, dict(res=1.0, tau=0.5, avg=True, fast=True, every=3, extra_bg=SWITCH + CROSS, cmem='score', hl=dict(kind='mar', ctx=2))
    conf7 = dict(table='out/llr8_mar2.json', clear=0.6, kappa=0.5)
