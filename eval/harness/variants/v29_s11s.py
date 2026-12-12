"""Step 11: v29_s10bh with the strict 'object in line' test of the switch class (SW_STRICT=1): a piece of ANY non-background label at the echo, in the
whole frame or in the zoomed crop, keeps the echo (not only a person piece or a hole)."""
from variants.v29_s10bh import Variant as B


class Variant(B):
    name = 'v29_s11s'
    env = {**B.env, 'SW_STRICT': '1'}
