"""Step 9, idea B: v29_s9og + the far crop's bodies handed to the echoes by order; an echo whose nearest body starts above its own row (median over pictures) is out (variants/order9.py)."""
from variants.v29_s9og import Variant as B


class Variant(B):
    name = 'v29_s9ogb'
    far_excl = 'median'
