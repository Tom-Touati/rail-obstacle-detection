"""Step 17: the core that transfers (v29_s9og) with dino.txt as the namer of every non-person row in place of CLIP's class word (variants/dinotxt17.py).
Confidences and alarms are the core's."""
from variants.v29_s9og import Variant as CORE


class Variant(CORE):
    name = 'v29_s17n'

    def extra_files(self):
        import os
        return super().extra_files() + [os.path.join(os.path.dirname(os.path.abspath(__file__)), 'dinotxt17.py')]

    def load(self, seg='none'):
        super().load(seg)
        from variants import dinotxt17
        dinotxt17.install(self); return self
