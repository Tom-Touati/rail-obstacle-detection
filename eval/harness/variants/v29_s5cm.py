"""Idea c, own narrow crop, with memory: low holes that CLIP calls switch furniture are held below the alarm (variants/veto.py, mode clip)."""
from variants.compose import Composite
from variants.veto import SWITCH


class Variant(Composite):
    name = 'v29_s5cm'
    masks, track, veto, naming = 'band', True, 'clipm', dict(res=1.0, tau=0.5, avg=True, fast=True, every=3, extra_bg=SWITCH)
