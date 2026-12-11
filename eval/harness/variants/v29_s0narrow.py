"""Step 0: v29 with the faster image model 'narrow' (segmenters.py)."""
from variants.compose import Composite


class Variant(Composite):
    name = 'v29_s0narrow'
    masks = 'narrow'
