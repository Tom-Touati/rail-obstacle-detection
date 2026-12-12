"""Step 8.2b (the user's idea): v29_s8n + a crop as wide as today's and twice as long along the track, straightened along the rail axis and letterboxed, class-token attention on the region. Scores not normalised (offline, normalising lowered the right names in every view). LLR tables refitted for this view."""
from variants.compose import Composite
from variants.veto import SWITCH, CROSS


class Variant(Composite):
    name = 'v29_s8l'
    masks, track, veto, crossing, naming = 'band', True, 'clipm', True, dict(res=1.0, tau=0.5, avg=True, fast=True, every=3, extra_bg=SWITCH + CROSS, cmem='score', hl=dict(kind='rect', ctx=2, focus='mar'))
    conf7 = dict(table='out/llr8_rect2m.json', clear=0.6, kappa=0.5)
