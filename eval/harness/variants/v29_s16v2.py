"""Step 16: v29_s16 with DINOv2 ViT-S/14 (facebook/dinov2-small, Apache-2.0) as the detector model: the strip at 42 px per metre (a patch is a third of a
metre, as with DINOv3 at 48), its own store and evidence fit."""
from variants.v29_s16 import Variant as S16


class Variant(S16):
    name = 'v29_s16v2'
    env = {**S16.env, 'D16_MODEL': 'v2'}
    dino16 = dict(table='out/step16/llr_dino16.json', store='out/step16/store_v2.npz', fuse=True, clip_conf=False)
