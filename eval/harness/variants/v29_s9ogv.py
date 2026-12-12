"""Step 9: v29_s9og with the far crop placed by the PREVIOUS picture's view (rail axis, horizon): the second look then needs only the picture, the radar and last picture's axis, and can run beside the whole-frame pass."""
from variants.v29_s9og import Variant as OG


class Variant(OG):
    name = 'v29_s9ogv'
    far_prev = True

