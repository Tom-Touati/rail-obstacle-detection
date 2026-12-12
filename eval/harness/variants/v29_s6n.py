"""Step 6, idea 3: v29_s5cm + naming crops only as wide as our track inside skeleton fork zones."""
from variants.compose import Composite
from variants.veto import SWITCH, CROSS


class Variant(Composite):
    name = 'v29_s6n'
    masks, track, forks, veto, naming = 'band', True, True, 'clipm', dict(res=1.0, tau=0.5, avg=True, fast=True, every=3, extra_bg=SWITCH, narrow_forks=True)
