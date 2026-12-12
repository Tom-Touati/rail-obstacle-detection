"""Idea a (height only): low holes inside a skeleton fork zone are held below the alarm (variants/veto.py, mode height)."""
from variants.compose import Composite
from variants.veto import SWITCH


class Variant(Composite):
    name = 'v29_s5a'
    masks, track, forks, veto, naming = 'band', True, True, 'height', dict(res=1.0, tau=0.5, avg=True, fast=True, every=3)
