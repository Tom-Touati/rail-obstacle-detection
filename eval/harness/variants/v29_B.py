"""Option B on the kept configuration (v29_s5f): only our own anchored track's rails are kept for the hole search, everywhere (variants/branch.py)."""
from variants.compose import Composite


class Variant(Composite):
    name = 'v29_B'
    masks, track, branch, naming = 'band', True, True, dict(res=1.0, tau=0.5, avg=True, fast=True, every=3)
