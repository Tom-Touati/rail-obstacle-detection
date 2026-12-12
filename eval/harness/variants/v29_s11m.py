"""Step 11: own masks + far crop + ownership of a body decided in metres through the recording's own camera (variants/order11.py) + hold. No switch class."""
from variants.v29_s9og import Variant as B


class Variant(B):
    name = 'v29_s11m'
    far_excl = 'metres'
    far_hold = 0.4
