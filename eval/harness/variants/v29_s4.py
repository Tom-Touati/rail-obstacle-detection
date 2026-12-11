"""Step 4: as step 3, crops from the full frame."""
from variants.compose import Composite


class Variant(Composite):
    name = 'v29_s4'
    masks, track, naming = 'band', True, dict(res=1.0, tau=0.5)
