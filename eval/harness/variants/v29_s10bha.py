"""Step 10 on the step-9 candidate: v29_s9ogbha + the 'switch' class of variants/switch10.py. The far crop's bodies stay with the order rule of
variants/order9.py; an echo explained as a switch is out of that rule's eligible echoes from the next picture on."""
import os

from variants.v29_s9ogbha import Variant as B

HERE = os.path.dirname(os.path.abspath(__file__))


class Variant(B):
    name = 'v29_s10bha'
    sw10 = dict(foot=False, switch=True)

    def extra_files(self):
        return super().extra_files() + [os.path.join(HERE, 'switch10.py')]

    def version(self):
        from variants import switch10 as S
        return super().version() + '-' + S.key(self.sw10)

    def load(self, seg='none'):
        super().load(seg)
        from variants import switch10
        switch10.install(self, **self.sw10); return self
