"""Step 10: v29_s9og + only the foot-in-line test of variants/switch10.py for the far crop's person term (no 'switch' class)."""
from variants.v29_s10 import Variant as S10


class Variant(S10):
    name = 'v29_s10f'
    sw10 = dict(foot=True, switch=False)
