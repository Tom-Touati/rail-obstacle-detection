"""Step 18 (night 2): v29_s16 with the strip detector of variants/dino18.py (step 16's continuity term + the before-only term at its own level).
V.dino18 = the detector spec; everything else is v29_s16's (evidence fit, store, fusion with a core thing row, CLIP name with the ring)."""
import os

from variants.v29_s16 import Variant as S16


class Variant(S16):
    name = 'v29_s18'
    dino18 = 'any:c2-8+b2-8@5'

    def extra_files(self):
        return super().extra_files() + [os.path.join(os.path.dirname(os.path.abspath(__file__)), 'dino18.py')]

    def version(self):
        return super().version() + '-' + self.dino18.replace(':', '_').replace('+', 'p').replace(';', '_').replace('@', 'a').replace('=', '')

    def load(self, seg='none'):
        from variants import dino16, dino18
        inst = dino16.install; dino16.install = lambda V, **kw: dino18.install(V, spec=self.dino18, **{k: v for k, v in kw.items()})
        try: super().load(seg)
        finally: dino16.install = inst
        return self
