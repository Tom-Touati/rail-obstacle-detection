"""Option A, crops only as wide as our track on v29_s5f, switch zones from the skeleton fork detector, threshold 0.6 (DEV tuning)."""
from variants.compose import Composite


class Variant(Composite):
    name = 'v29_A6n'
    masks, track, forks, option_a, naming = 'band', True, True, 0.6, dict(res=1.0, tau=0.5, avg=True, fast=True, every=3, extra_bg=('rail points',))
