"""Step 8.11: v29_s8r + more prompts for the NAME (variants/words8.py): person variants summed into 'person' (a radar row may be named 'person'), and expected railway furniture as its own answer: a row with a hole whose ring crop's top answer is infrastructure is named 'infrastructure' and held below the alarm. Confidences keep the old prompt set."""
from variants.compose import Composite
from variants.veto import SWITCH, CROSS
from variants.words8 import PERSON_AB, INFRA_B


class Variant(Composite):
    name = 'v29_s8q'
    masks, track, veto, crossing, naming = 'band', True, 'clipm', True, dict(res=1.0, tau=0.5, avg=True, fast=True, every=3, extra_bg=SWITCH + CROSS, cmem='score', hl=dict(kind='ell', ctx=1, name_only=True), ext=dict(person=PERSON_AB, infra=INFRA_B))
    conf7 = dict(table='out/llr_clean8.json', clear=0.6, kappa=0.5)
