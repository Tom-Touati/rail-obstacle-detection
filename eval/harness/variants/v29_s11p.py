"""Step 11: v29_s10bh with the one ride-fitted number that could be replaced at no cost: the foot-row offset of the in-line object test is 0
(the calibration's own foot row) instead of 3.4 rows measured on the ride's two workers. Ride: 649 / 576 m, as v29_s10bh (explain11.py)."""
from variants.v29_s10bh import Variant as B


class Variant(B):
    name = 'v29_s11p'
    env = {**B.env, 'SW_OFF': '0.0'}
