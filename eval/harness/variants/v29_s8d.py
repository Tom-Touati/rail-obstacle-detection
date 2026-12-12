"""Step 8.3: v29_s8u + names from the logit difference T.crop - mean(T.refs) (refs = the 3 nearest bank crops and the branch rail's crops found in the mask), softmax with the background prompts kept. LLR tables refitted (o_diff, u_nn)."""
from variants.compose import Composite
from variants.veto import SWITCH, CROSS


class Variant(Composite):
    name = 'v29_s8d'
    masks, track, veto, crossing, naming = 'band', True, 'clipm', True, dict(res=1.0, tau=0.5, avg=True, fast=True, every=3, extra_bg=SWITCH + CROSS, cmem='score', base=dict(mode='diff', k=3))
    conf7 = dict(table='out/llr8_diff.json', clear=0.6, kappa=0.5)
