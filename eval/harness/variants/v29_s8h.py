"""Step 8.5: v29_s8n with CLIP's zero-shot object score replaced by a small trained head on the frozen embedding (out/head8.json: logistic regression, thing vs nothing, DEV crops of RailGoerl24 only; head8.py). LLR table from its leave-one-recording-out scores (out/llr8_head.json). Names are still zero-shot."""
from variants.compose import Composite
from variants.veto import SWITCH, CROSS


class Variant(Composite):
    name = 'v29_s8h'
    masks, track, veto, crossing, naming = 'band', True, 'clipm', True, dict(res=1.0, tau=0.5, avg=True, fast=True, every=3, extra_bg=SWITCH + CROSS, cmem='score', head='out/head8.json')
    conf7 = dict(table='out/llr8_head.json', clear=0.6, kappa=0.5)
