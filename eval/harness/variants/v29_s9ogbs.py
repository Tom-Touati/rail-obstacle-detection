"""Step 9: idea B + C + A in one sum per echo: the crop body's soft score and the vest cue at the body's column, collected only by the echo that idea B's order rule gives the body to; name earned at 2.0, kept until 0.5."""
from variants.v29_s9ogb import Variant as B


class Variant(B):
    name = 'v29_s9ogbs'
    vest9 = dict(level=2.0, low=0.5, gate=True)
