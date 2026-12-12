"""Step 11: v29_s10bh without the order rule's exclusion test (an echo is never ruled out because its nearest body sits above its row; bodies are still
handed out in order, the hold and the switch class stay). The exclusion's 2 rows were set on the ride and rule out the true echo on other cameras
(RESULTS.md 11.6). Ride: 647 / 526 m at 1 x (v29_s10bh 649 / 576)."""
from variants.v29_s10bh import Variant as B


class Variant(B):
    name = 'v29_s11n'
    env = {**B.env, 'O9_ABOVE': '1e9'}
