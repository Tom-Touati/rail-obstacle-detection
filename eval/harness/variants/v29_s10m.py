"""Step 10, mask-only study row (no CLIP, no far crop; runs anywhere): v29 + rail tracking on the stored whole-frame masks + the switch map of
variants/switch10.py. Used by switch10_eval.py for the switch recogniser alone."""
import os

from variants.compose import Composite

HERE = os.path.dirname(os.path.abspath(__file__))


class Variant(Composite):
    name = 'v29_s10m'
    masks, track = 'own', True

    def extra_files(self):
        return super().extra_files() + [os.path.join(HERE, 'switch10.py')]

    def load(self, seg='none'):
        super().load(seg)
        from variants import switch10
        switch10.install(self, foot=False, switch=True); return self
