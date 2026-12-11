"""Step 2: + forks of the rail mask labelled infrastructure (variants/forks.py)."""
from variants.compose import Composite


class Variant(Composite):
    name = 'v29_s2'
    masks, track, forks = 'band', True, True
