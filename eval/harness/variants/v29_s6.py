"""Step 6: + per-object summed log-probabilities, name only with a margin over the runner-up, else 'unknown obstacle'."""
from variants.compose import Composite


class Variant(Composite):
    name = 'v29_s6'
    masks, track, naming = 'band', True, dict(res=1.0, tau=0.5, avg=True, track=True, margin=1.0)
