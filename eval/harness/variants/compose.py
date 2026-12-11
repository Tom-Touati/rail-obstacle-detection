"""One class for the step-2 chain: which image model, and which steps are on. Each step file only sets its switches."""
import os

from variants.v29 import Variant as V29

HERE = os.path.dirname(os.path.abspath(__file__))


class Composite(V29):
    masks, track, forks, n9, naming = None, False, False, False, None      # naming = dict for variants/naming.Namer

    def extra_files(self):
        f = [os.path.join(HERE, n + '.py') for n, on in (('track', self.track), ('forks', self.forks), ('n9', self.n9), ('naming', self.naming)) if on]
        return f + ([os.path.join(os.path.dirname(HERE), 'segmenters.py')] if self.masks else [])

    def version(self):
        return super().version() + ('' if not self.naming else '-' + str(abs(hash(str(sorted(self.naming.items())))) % 10 ** 6))

    def load(self, seg='none'):
        super().load(seg)
        if self.forks:
            from variants import forks
            forks.attach(self, defer=self.naming is not None)
        if self.naming is not None:
            from variants import naming
            naming.attach(self, **self.naming)
        return self

    def start(self, pk):
        super().start(pk)
        if self.track:
            from variants import track
            track.install(self.p)
        if self.n9:
            from variants import n9
            n9.install(self)
        if self.naming is not None: self.namer.mem.clear()
