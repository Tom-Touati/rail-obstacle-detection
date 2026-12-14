"""Night 2, v42 = v41j with ONE change, the switch word (14 Dec): for an echo v41j already treats as at a switch (its span test), the word is
'object on switch' once the mean of the in-rails masked-DINOv3 scores of pictures k, k-2, k-4 reaches the artefact's threshold
(variants/mdsw.py, rail_models/mdino_switch.npz; night_b exp/mdino, o_mdino_cc.md), else 'empty switch'. Words move forward only (as v41j);
the confidence, sw_safe and everything else are untouched. The score is computed only for echoes at a switch, on the strip detector's features."""
from variants.v41j import Variant as V41j


class Variant(V41j):
    name = 'v42'
    all30 = {**V41j.all30, 'mdsw': True}
