"""Step 6, idea 2: v29_s5cm + crossing rule (a low hole covering 80 % of the band and 1.5 m long, called background by the narrow CLIP crop, with level-crossing prompts, is held below the alarm, persons included)."""
from variants.compose import Composite
from variants.veto import SWITCH, CROSS


class Variant(Composite):
    name = 'v29_s6x'
    masks, track, veto, crossing, naming = 'band', True, 'clipm', True, dict(res=1.0, tau=0.5, avg=True, fast=True, every=3, extra_bg=SWITCH + CROSS)
