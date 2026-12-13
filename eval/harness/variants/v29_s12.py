"""Step 12: v29_s10bh with the far crop enhanced before the segmenter's second look (sr12.py). One class per method is made by `make`; the files
v29_s12_<method>.py only name it. sr = method of sr12.METHODS; zmax = how far out the second look is taken (crop25: 700 m)."""
import os

from variants.v29_s10bh import Variant as B

HERE = os.path.dirname(os.path.abspath(__file__))


class Variant(B):
    name = 'v29_s12'
    sr, zmax = 'bilinear', None
    needs_image = True

    def extra_files(self):
        return super().extra_files() + [os.path.join(os.path.dirname(HERE), n) for n in ('sr12.py', 'sr12_models.py')]

    def version(self):
        return super().version() + f'-{self.sr}' + (f'-z{self.zmax}' if self.zmax else '')

    def load(self, seg='none'):
        super().load(seg)
        import sr12
        sr12.install(self, self.sr, self.zmax); return self


def make(method, zmax=None):
    return type('Variant', (Variant,), dict(name='v29_s12_' + method + (f'_z{zmax}' if zmax else ''), sr=method, zmax=zmax))
