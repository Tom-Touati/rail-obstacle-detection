"""Step 9: v29_s9og with every mask-reading step (evidence, holes, person label, ring, far-crop placing) on the PREVIOUS picture's mask: what it costs to take the segmenter off the critical path."""
from variants.v29_s9og import Variant as OG


class Variant(OG):
    name = 'v29_s9ogl'
    mask_lag = 1

