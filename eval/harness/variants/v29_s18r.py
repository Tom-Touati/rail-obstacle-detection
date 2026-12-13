"""Step 18 (night 2): v29_s18p with the strip candidate's range given to the camera-only person row as well (18.11)."""
from variants.v29_s18k import Variant as K


class Variant(K):
    name = 'v29_s18r'
    dino18 = dict(K.dino18, fuse_person='range')
