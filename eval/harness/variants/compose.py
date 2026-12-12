"""One class for the step-2 chain: which image model, and which steps are on. Each step file only sets its switches."""
import os

from variants.v29 import Variant as V29

HERE = os.path.dirname(os.path.abspath(__file__))


class Composite(V29):
    masks, track, forks, n9, naming = None, False, False, False, None      # naming = dict for variants/naming.Namer
    conf7 = None                                                                                          # step 7.5: dict(table=..., clear=, kappa=) for variants/conf7.py
    branch, option_a, veto, crossing = False, None, None, False                                          # option B (branch.py) / option A (option_a.py: its threshold)
    person9 = None                                                                                        # step 9: dict(level=, seg=, clip=) for variants/person9.py (fused person evidence)

    def extra_files(self):
        f = [os.path.join(HERE, n + '.py') for n, on in (('track', self.track), ('forks', self.forks), ('n9', self.n9), ('naming', self.naming), ('branch', self.branch), ('option_a', self.option_a), ('veto', self.veto), ('conf7', self.conf7), ('person9', self.person9)) if on]
        n8 = self.naming and (self.naming.get('hl') or self.naming.get('base'))                               # step 8 modules and tables are part of the cache key only when used
        f += [os.path.join(HERE, n + '.py') for n in ('highlight', 'region')] if n8 else []
        f += [os.path.join(os.path.dirname(HERE), self.naming['hl']['norm'])] if n8 and (self.naming.get('hl') or {}).get('norm') else []
        f += [os.path.join(os.path.dirname(HERE), self.naming['head'])] if self.naming and self.naming.get('head') else []
        return f + ([os.path.join(os.path.dirname(HERE), 'segmenters.py')] if self.masks else [])

    def version(self):
        import hashlib
        k = str([sorted((self.naming or {}).items()), self.option_a, self.branch, self.forks, self.veto, self.crossing] + ([sorted(self.conf7.items()), open(os.path.join(os.path.dirname(HERE), self.conf7['table']), encoding='utf-8').read()] if self.conf7 else []) + [os.environ.get('FORK_MODE', 'pieces') if self.forks else ''] + ([sorted(self.person9.items())] if self.person9 else []))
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
        if self.conf7 is not None:
            from variants import conf7
            kw = dict(self.conf7); conf7.install(self, os.path.join(os.path.dirname(HERE), kw.pop('table')), **kw)
        if self.person9 is not None:
            from variants import person9
            person9.install(self, **self.person9)
        return self

    def start(self, pk):
        super().start(pk)
        if self.env.get('V25_CROP') == '1' and getattr(self.p, 'far', None) is None:      # step 9: v25's far crop with stored whole-frame masks (the crops are segmented live; one network per process)
            import crop25
            if not hasattr(crop25, '_net9'):
                C = crop25.CropNet; crop25._net9 = []; crop25.CropNet = lambda seg: (crop25._net9 or crop25._net9.append(C(seg)) or crop25._net9)[0]
            self.p.far = crop25.FarCrop(self.p.seg)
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
        if self.naming is not None:
            self.namer.mem.clear(); self._mi = -1
            for d in (getattr(self.namer, 'cm', {}), getattr(self.namer, 'sm', {})): [q.clear() for q in d.values()]
