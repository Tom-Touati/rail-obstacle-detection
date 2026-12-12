"""Step 9: idea B + C (simplest): v29_s9ogb, and an eligible echo keeps the crop term in a missed picture when it had its body in 40 % of the recent ones."""
from variants.v29_s9ogb import Variant as B


class Variant(B):
    name = 'v29_s9ogbh'
    far_hold = 0.4
