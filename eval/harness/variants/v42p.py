"""v42p = v42 with two concurrency options (patch42b): par_strip (the strip + its DINOv3 features of a picture run in their own thread / CUDA
stream while the base pipeline runs; same inputs: the axis of the previous picture) and mdsw_lag (the switch score of picture i is read from
picture i+1 on). Rows equal v42's apart from switch words moved by the one-picture lag."""
from variants.v42 import Variant as V42


class Variant(V42):
    name = 'v42p'
    all30 = {**V42.all30, 'par_strip': True, 'mdsw_lag': True}
