"""Step 18 (night 2), study rows without the dino.txt namer: v29_s18 with the rebuilt store and its evidence fit, fuse_person='range'."""
from variants.v29_s18 import Variant as S


class Variant(S):
    name = 'v29_s18a'
    dino16 = dict(S.dino16, table='out/step18/llr18_v3.json', store='out/step18/store18_v3.npz')
    dino18 = dict(S.dino18, fuse_person='range')
