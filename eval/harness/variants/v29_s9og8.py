"""Step 18 (night 2): v29_s9og with the far crop at 8 x beyond 400 m, read at the external level of false rate far25 (far18.py, far18_x.json)."""
from variants.v29_s9og6 import Variant as X6


class Variant(X6):
    name = 'v29_s9og8'
    far18 = dict(zoom=8, false_rate='far25')
