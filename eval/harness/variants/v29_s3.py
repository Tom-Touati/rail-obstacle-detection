"""Step 3: kept chain + CLIP naming, crops from the half-size frame, one picture at a time (variants/naming.py)."""
from variants.compose import Composite


class Variant(Composite):
    name = 'v29_s3'
    masks, track, naming = 'band', True, dict(res=0.5, tau=0.5)
