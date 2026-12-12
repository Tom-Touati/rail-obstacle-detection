"""Step 8.8 (motor cover): v29_s8n + a low camera-only hole (under 0.5 m, no radar echo of its own) inside a fork zone of the skeleton detector is held below the alarm as track furniture even when CLIP names it as a thing (veto mode clipmf)."""
from variants.compose import Composite
from variants.veto import SWITCH, CROSS


class Variant(Composite):
    name = 'v29_s8f'
    masks, track, veto, crossing, naming = 'band', True, 'clipmf', True, dict(res=1.0, tau=0.5, avg=True, fast=True, every=3, extra_bg=SWITCH + CROSS, cmem='score')
    forks = True
    conf7 = dict(table='out/llr_clean8.json', clear=0.6, kappa=0.5)
