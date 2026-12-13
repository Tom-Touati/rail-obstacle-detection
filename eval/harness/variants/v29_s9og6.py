"""Step 18 (night 2): the transferable core v29_s9og with the far crop's second look at 6 x beyond 400 m (far18.py): the person map of the 6 x
crop read at a level taken from external data at a fixed false rate (far18_x.json); the 4 x crop is still passed and its rail map kept."""
import os

from variants.v29_s9og import Variant as CORE

HERE = os.path.dirname(os.path.abspath(__file__))


class Variant(CORE):
    name = 'v29_s9og6'
    far18 = dict(zoom=6, false_rate='0.05')
    needs_image = True

    def extra_files(self):
        return super().extra_files() + [os.path.join(os.path.dirname(HERE), n) for n in ('far18.py', 'sr12.py', 'far18_x.json')]

    def version(self):
        return super().version() + f"-x{self.far18['zoom']}-{self.far18['false_rate']}"

    def load(self, seg='none'):
        super().load(seg)
        import far18
        far18.install(self, **self.far18); return self
