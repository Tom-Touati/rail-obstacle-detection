"""Step 18 (night 2): v29_s16 with the strip detector of variants/dino18.py (step 16's continuity term + the before-only term at its own level)
and the track-averaged embedding for the k-NN. V.dino18 = dict(spec=..., navg=...) on top of v29_s16's V.dino16 (evidence fit, store, fusion with a
core thing row, CLIP name with the ring)."""
import os

from variants.v29_s16 import Variant as S16


class Variant(S16):
    name = 'v29_s18'
    dino18 = dict(spec='any:c2-8+b2-8@5', navg=5)

    def extra_files(self):
        return super().extra_files() + [os.path.join(os.path.dirname(os.path.abspath(__file__)), 'dino18.py')]

    def version(self):
        return super().version() + '-' + ''.join(c if c.isalnum() else '_' for c in str(sorted(self.dino18.items())))

    def load(self, seg='none'):
        os.environ.update(self.env)                                                    # D16_MODEL must be set BEFORE variants.dino16 is first imported (it reads the model at import; base.load sets the env only inside super().load)
        from variants import dino16, dino18
        inst = dino16.install; dino16.install = lambda V, **kw: dino18.install(V, **kw, **self.dino18)       # v29_s16.load calls dino16.install(self, **self.dino16)
        try: super().load(seg)
        finally: dino16.install = inst
        return self
