"""Step 7.2: v29_s6x + the naming crop shown as 'both' (variants/naming.styled: thin red ellipse / blur outside it, around a 1.8 m thing on the foot point)."""
from variants.compose import Composite
from variants.veto import SWITCH, CROSS


class Variant(Composite):
    name = 'v29_s7b'
    masks, track, veto, crossing, naming = 'band', True, 'clipm', True, dict(res=1.0, tau=0.5, avg=True, fast=True, every=3, extra_bg=SWITCH + CROSS, style='both')
