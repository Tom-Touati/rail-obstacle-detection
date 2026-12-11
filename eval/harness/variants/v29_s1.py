"""Step 1: + blobs tracked along the rail (variants/track.py)."""
from variants.compose import Composite


class Variant(Composite):
    name = 'v29_s1'
    masks, track = 'band', True
