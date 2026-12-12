"""Step 8.1: v29_s7k with the LLR tables refitted on negatives that are on the track (out/llr_clean8.json: calib8_set.py, calib8_llr.py). Nothing else changes."""
from variants.compose import Composite
from variants.veto import SWITCH, CROSS


class Variant(Composite):
    name = 'v29_s8n'
    masks, track, veto, crossing, naming = 'band', True, 'clipm', True, dict(res=1.0, tau=0.5, avg=True, fast=True, every=3, extra_bg=SWITCH + CROSS, cmem='score')
    conf7 = dict(table='out/llr_clean8.json', clear=0.6, kappa=0.5)
