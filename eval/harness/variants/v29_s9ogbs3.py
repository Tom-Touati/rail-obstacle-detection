"""Step 9: v29_s9ogbs with the name earned at 3.0."""
from variants.v29_s9ogb import Variant as B


class Variant(B):
    name = 'v29_s9ogbs3'
    vest9 = dict(level=3.0, low=0.5, gate=True)
