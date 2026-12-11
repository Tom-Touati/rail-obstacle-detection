"""Option A, crops only as wide as our track, threshold 0.8 (DEV tuning)."""
from variants.compose import Composite


class Variant(Composite):
    name = 'v29_A8n'
    masks, track, forks, option_a, naming = 'band', True, True, 0.8, dict(res=1.0, tau=0.5, avg=True, fast=True, every=3, extra_bg=('rail points',))
