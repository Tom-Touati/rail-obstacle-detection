"""patch42: applies v42's switch-word change (mdsw) to an all30.py (the packaged solution's copy). python patch42.py ALL30_PY"""
import sys
METHOD = '    def mdsw_on(self, T, odo):\n        """v42: \'object on switch\' when the mean of the in-rails masked-DINOv3 scores of pictures k, k-2, k-4 (those scored) reaches the artefact\'s\n        threshold (variants/mdsw.py). Scored only here, i.e. only for an echo at a switch, on this picture\'s strip (the strip detector\'s features)"""\n        t0 = time.perf_counter(); k = self.k\n        if getattr(self, \'_mds\', None) is None:\n            from variants import mdsw\n            self._mds = mdsw.Scorer()\n        d = T.__dict__.setdefault(\'mds\', {})\n        if getattr(self, \'_stk\', None) == k and k not in d:\n            F = getattr(self.V._dn, \'F\', None)\n            if F is None and getattr(self, \'_st\', None) is not None: F = self._mds.feats(self._st)\n            s_ = self._mds.score(F, self.det.zc, T.s - odo, self.V.P.F_FOOT / self.V.P.F_PX)\n            if s_ is not None: d[k] = s_\n            if os.environ.get(\'MDSW_LOG\'):\n                with open(os.environ[\'MDSW_LOG\'], \'a\', encoding=\'utf-8\') as fh: fh.write(json.dumps(dict(pk=self.pk.get(\'name\'), k=k, id=T.id, z=round(float(T.s - odo), 1), s=s_)) + \'\\n\')\n        v = [d[j] for j in (k, k - 2, k - 4) if j in d]; self.ms[\'mdsw\'] = self.ms.get(\'mdsw\', 0.0) + 1e3 * (time.perf_counter() - t0)\n        return len(v) == 3 and float(np.mean(v)) >= self._mds.thr                        # the rule is the mean over pictures k, k-2, k-4: decided only once all three are scored\n\n'
p = sys.argv[1]; s = open(p, encoding='utf-8', newline='').read(); nl = '\r\n' if '\r\n' in s else '\n'; s = s.replace('\r\n', '\n')


def rep(a, b):
    global s
    assert s.count(a) == 1, (a[:60], s.count(a)); s = s.replace(a, b)


rep("dino=True, dino_spec=None, swword=False,", "dino=True, dino_spec=None, mdsw=False, swword=False,")
rep("A = self.V._dn(D.strip(img, uc, self.det.g, (self.det.v, self.det.s, self.det.nr))); out = []", "self._st = D.strip(img, uc, self.det.g, (self.det.v, self.det.s, self.det.nr)); self._stk = self.k; A = self.V._dn(self._st); out = []")
rep("rec_ = list(T.fq)[-c['SW2_N']:]; T.onw = T.onw or sum(rec_) >= c['SW2_K']", "rec_ = list(T.fq)[-c['SW2_N']:]; T.onw = T.onw or (self.mdsw_on(T, odo) if c['mdsw'] else sum(rec_) >= c['SW2_K'])      # v42 (mdsw): the masked-DINOv3 in-rails score instead of the detection count")
a = "    # ------------------------------------------------------------------ candidates of this picture"
rep(a, METHOD + a)
open(p, 'w', encoding='utf-8', newline='').write(s.replace('\n', nl)); print('patched', p)
