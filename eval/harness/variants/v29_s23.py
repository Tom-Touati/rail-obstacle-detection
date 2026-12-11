"""Variant 2+3 (coordinator's request): forks of step 2, but inside a fork zone a row (not a person) keeps its alarm only if CLIP (step 3 settings)
names it as a thing, above the DEV threshold; background prompts include 'a railway switch' and 'rail points'. Elsewhere as step 3."""
from variants.compose import Composite


class Variant(Composite):
    name = 'v29_s23'
    masks, track, forks, naming = 'band', True, True, dict(res=0.5, tau=0.5, extra_bg=('rail points',))
