"""Step 9: idea A alone on the own whole-frame masks (no far crop): hi-vis vest over dark legs at the radar range (variants/vest9.py)."""
from variants.v29_s9o import Variant as B


class Variant(B):
    name = 'v29_s9oa'
    vest9 = dict(level=2.0)
