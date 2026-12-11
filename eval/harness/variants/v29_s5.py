"""Step 5: + several pictures per object (mean embedding; ECC align-and-stack for small things)."""
from variants.compose import Composite


class Variant(Composite):
    name = 'v29_s5'
    masks, track, naming = 'band', True, dict(res=1.0, tau=0.5, avg=True)
