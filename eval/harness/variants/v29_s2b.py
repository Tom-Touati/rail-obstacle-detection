"""Step 2b: kept chain + one body two echoes, known switches last (variants/n9.py)."""
from variants.compose import Composite


class Variant(Composite):
    name = 'v29_s2b'
    masks, track, n9 = 'band', True, True
