"""One class for the step-2 chain: which image model, and which steps are on. Each step file only sets its switches."""
import os

from variants.v29 import Variant as V29

HERE = os.path.dirname(os.path.abspath(__file__))


class Composite(V29):
    masks, track, forks, n9, naming = None, False, False, False, None      # naming = dict for variants/naming.Namer
    branch, option_a, veto, crossing = False, None, None, False                                          # option B (branch.py) / option A (option_a.py: its threshold)

    def extra_files(self):
        f = [os.path.join(HERE, n + '.py') for n, on in (('track', self.track), ('forks', self.forks), ('n9', self.n9), ('naming', self.naming), ('branch', self.branch), ('option_a', self.option_a), ('veto', self.veto)) if on]
        return f + ([os.path.join(os.path.dirname(HERE), 'segmenters.py')] if self.masks else [])

    def version(self):
        import hashlib
        k = str([sorted((self.naming or {}).items()), self.option_a, self.branch, self.forks, self.veto, self.crossing, os.environ.get('FORK_MODE', 'pieces') if self.forks else ''])
        return super().version() + '-' + hashlib.md5(k.encode()).hexdigest()[:8]          # every switch of the step is in the cache key

    def load(self, seg='none'):
        super().load(seg)
        if self.forks:
            from variants import forks
            forks.attach(self, defer=self.naming is not None)
        if self.naming is not None:
            from variants import naming
            naming.attach(self, **self.naming)
        if self.option_a is not None:
            from variants import option_a
            option_a.install(self, tau=self.option_a)
        if self.veto is not None:
            from variants import veto
            veto.install(self, mode=self.veto, crossing=self.crossing)
        return self

    def start(self, pk):
        super().start(pk)
        if self.track:
            from variants import track
            track.install(self.p)
        if self.n9:
            from variants import n9
            n9.install(self)
        if self.branch:
            from variants import branch
            branch.install(self)
        if getattr(self, 'fork_cells', None) is not None: self.fork_cells.clear()
        if getattr(self, '_veto_h', None) is not None: self._veto_h.clear(); self._veto_m.clear(); self._veto_g.clear()
        if getattr(self, '_oa_st', None) is not None: self._oa_st.update(c={}, nid=0)      # every recording starts empty
        if self.naming is not None: self.namer.mem.clear()
