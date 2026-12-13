"""Step 18 (night 2): v29_s9og with the far crop at 6 x beyond 400 m, read at the external level of false rate 0.05 (far18.py, far18_x.json)."""
from variants.v29_s9og6 import Variant as X6


class Variant(X6):
    name = 'v29_s9og6s'
    far18 = dict(zoom=6, false_rate='0.05')
