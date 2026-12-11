"""Kept configuration v29_s5, made cheaper where it is free: one batched fp16 CLIP call per picture, a new embedding per object only every 3rd picture
(the running size-weighted average is kept in between), text embeddings computed once."""
from variants.compose import Composite


class Variant(Composite):
    name = 'v29_s5f'
    masks, track, naming = 'band', True, dict(res=1.0, tau=0.5, avg=True, fast=True, every=3)
