"""Step 11, the version that survives the transfer check: own whole-frame masks + far crop + ownership of a body decided in metres through the
recording's own camera (variants/order11.py). No hold (no effect on the ride or outside once the ownership is in metres), no switch class
(it names real things lying on a switch 'switch'). Ride: 598 / 453 m at 1 x."""
from variants.v29_s11m import Variant as B


class Variant(B):
    name = 'v29_s11q'
    far_hold = 0.0
