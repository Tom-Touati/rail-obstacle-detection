"""Step 18 (night 2): v29_s18k with the strip candidate's evidence also added to a camera-only person row of the core at its place (18.11)."""
from variants.v29_s18k import Variant as K


class Variant(K):
    name = 'v29_s18p'
    dino18 = dict(K.dino18, fuse_person=True)
