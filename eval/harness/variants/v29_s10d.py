"""Step 10, debug row: v29_s9og with variants/switch10.py installed but both parts off (rows = v29_s9og's; only the logs are wanted)."""
from variants.v29_s10 import Variant as S10


class Variant(S10):
    name = 'v29_s10d'
    sw10 = dict(foot=False, switch=False)
