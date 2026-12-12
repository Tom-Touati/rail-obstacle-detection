"""Step 13: v29_s10bh + the class-agnostic cue of contrast13.py / cls13.py / cue13.py (file BG_CUE) on radar rows farther than 150 m."""
from variants.v29_s13d import Variant as B


class Variant(B):
    name = 'v29_s13a'
    bg13 = dict(mode='cue', level=2.0, name=2.0)
