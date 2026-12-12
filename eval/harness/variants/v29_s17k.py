"""Step 17: v29_s17n plus the DINOv3 strip candidates of v29_s16 (k-NN 'a thing' share as their evidence); dino.txt names their rows from the patches
inside the region's ring."""
from variants.v29_s16 import Variant as S16


class Variant(S16):
    name = 'v29_s17k'
    keep_el = True                                  # the branch's rows carry their region's ellipse to the namer

    def extra_files(self):
        import os
        return super().extra_files() + [os.path.join(os.path.dirname(os.path.abspath(__file__)), 'dinotxt17.py')]

    def load(self, seg='none'):
        super().load(seg)
        from variants import dinotxt17
        dinotxt17.install(self); return self
