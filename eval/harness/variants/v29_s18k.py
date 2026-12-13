"""Step 18, the whole of it in one variant: v29_s18 (strip detector with the before-only term, track-averaged embedding) with the rebuilt store
and its evidence fit, and dino.txt naming every non-person row, the strip candidates in two steps (variants/dinotxt18.py).
Run with TORCH_HOME=<dino.txt hub folder> PYTHONPATH=<ftfy>."""
import os

from variants.v29_s18 import Variant as S18


class Variant(S18):
    name = 'v29_s18k'
    keep_el = True                                  # the branch's rows carry their region's ellipse to the namer
    dino16 = dict(S18.dino16, table='out/step18/llr18_v3.json', store='out/step18/store18_v3.npz')

    def extra_files(self):
        return super().extra_files() + [os.path.join(os.path.dirname(os.path.abspath(__file__)), 'dinotxt18.py')]

    def load(self, seg='none'):
        super().load(seg)
        from variants import dinotxt18
        dinotxt18.install(self); return self
