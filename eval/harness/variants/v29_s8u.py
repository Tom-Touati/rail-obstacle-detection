"""Step 8.3: v29_s8n + the unusual score from the nearest neighbour in a bank of the last 40 clean clear-track crops of the size bin (was: their median); bank crops only where the mask shows our whole track. LLR table for u refitted (u_nn)."""
from variants.compose import Composite
from variants.veto import SWITCH, CROSS


class Variant(Composite):
    name = 'v29_s8u'
    masks, track, veto, crossing, naming = 'band', True, 'clipm', True, dict(res=1.0, tau=0.5, avg=True, fast=True, every=3, extra_bg=SWITCH + CROSS, cmem='score', base=dict(mode='u'))
    conf7 = dict(table='out/llr8_unn.json', clear=0.6, kappa=0.5)
