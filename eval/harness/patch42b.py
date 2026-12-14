"""patch42b: on an all30.py already patched by patch42.py, adds v42p's two concurrency options (both off by default):
  par_strip   the strip warp + DINOv3 strip features of picture i (axis = picture i-1's rail mask, so independent of picture i's segmentation) start
              in their own thread and CUDA stream when the picture arrives and run while the base pipeline (segmenter, far crop, rail holes) runs;
              the layer's strip stage then takes the finished result (same inputs, same network: the same numbers).
  mdsw_lag    the masked-DINOv3 switch score of picture i is started in its own thread / CUDA stream and read from picture i+1 on (blocking on
              it there, so the result does not depend on timing); the word at i uses scores up to i-1 (mean over the latest finished j, j-2, j-4).
The switch scorer is loaded and warmed up when the layer is built.   python patch42b.py ALL30_PY"""
import sys
p = sys.argv[1]; s = open(p, encoding='utf-8', newline='').read(); nl = '\r\n' if '\r\n' in s else '\n'; s = s.replace('\r\n', '\n')


def rep(a, b):
    global s
    assert s.count(a) == 1, (a[:70], s.count(a)); s = s.replace(a, b)


rep("dino=True, dino_spec=None, mdsw=False,", "dino=True, dino_spec=None, mdsw=False, mdsw_lag=False, par_strip=False,")
rep("            self.store = Store30(c_['_store'], leave=getattr(V, '_pksrc', None)) if c_.get('_store') else None\n",
    "            self.store = Store30(c_['_store'], leave=getattr(V, '_pksrc', None)) if c_.get('_store') else None\n"
    "        if c_.get('mdsw'):                                                                   # v42: the switch scorer is loaded and warmed up here, not in a picture\n"
    "            from variants import mdsw\n"
    "            self._mds = mdsw.Scorer(); self._mds.warm(self.det.zc, V.P.F_FOOT / V.P.F_PX) if self.det is not None else None\n"
    "\n"
    "    def prestrip(self, img):\n"
    "        \"\"\"par_strip: the strip and its DINOv3 features of this picture in a worker thread and CUDA stream (axis = the previous picture's)\"\"\"\n"
    "        import torch\n"
    "        if getattr(self, '_pool', None) is None:\n"
    "            import concurrent.futures as cf\n"
    "            self._pool = cf.ThreadPoolExecutor(1); self._sst = torch.cuda.Stream() if torch.cuda.is_available() else None\n"
    "        uc, D, g, geo, dn, st_ = self.uc, self.D, self.det.g, (self.det.v, self.det.s, self.det.nr), self.V._dn, self._sst\n"
    "        if st_ is not None: st_.wait_stream(torch.cuda.current_stream())\n"
    "\n"
    "        def run():\n"
    "            x = D.strip(img, uc, g, geo)\n"
    "            if st_ is None: A = dn(x)\n"
    "            else:\n"
    "                with torch.cuda.stream(st_): A = dn(x)\n"
    "                st_.synchronize()\n"
    "            return uc, x, A, dn.F\n"
    "        return self._pool.submit(run)\n")
rep("self._st = D.strip(img, uc, self.det.g, (self.det.v, self.det.s, self.det.nr)); self._stk = self.k; A = self.V._dn(self._st); out = []",
    "pre = self.__dict__.pop('_pre', None); pre = pre.result() if pre is not None else None\n"
    "        if pre is not None and pre[0] is uc: self._st, A = pre[1], pre[2]; self.V._dn.F = pre[3]          # par_strip: computed while the base pipeline ran\n"
    "        else: self._st = D.strip(img, uc, self.det.g, (self.det.v, self.det.s, self.det.nr)); A = self.V._dn(self._st)\n"
    "        self._stk = self.k; out = []")
rep("        if getattr(self, '_mds', None) is None:\n            from variants import mdsw\n            self._mds = mdsw.Scorer()\n        d = T.__dict__.setdefault('mds', {})\n",
    "        if getattr(self, '_mds', None) is None:\n            from variants import mdsw\n            self._mds = mdsw.Scorer()\n        d = T.__dict__.setdefault('mds', {})\n"
    "        if self.c.get('mdsw_lag'):                                                           # one picture behind: collect the earlier pictures' scores, start this one's\n"
    "            q = T.__dict__.setdefault('mdq', {})\n"
    "            for kk in sorted(q):\n"
    "                if kk < k:\n"
    "                    s_ = q.pop(kk).result()\n"
    "                    if s_ is not None: d[kk] = s_\n"
    "                    if os.environ.get('MDSW_LOG'):\n"
    "                        with open(os.environ['MDSW_LOG'], 'a', encoding='utf-8') as fh: fh.write(json.dumps(dict(pk=self.pk.get('name'), k=kk, id=T.id, s=s_, lag=1)) + '\\n')\n"
    "            if getattr(self, '_stk', None) == k and k not in d and k not in q:\n"
    "                q[k] = self._mds.submit(getattr(self.V._dn, 'F', None), self.det.zc, T.s - odo, self.V.P.F_FOOT / self.V.P.F_PX)\n"
    "            j = max(d) if d else None; v = [d[x] for x in (j, j - 2, j - 4) if x in d] if j is not None else []\n"
    "            self.ms['mdsw'] = self.ms.get('mdsw', 0.0) + 1e3 * (time.perf_counter() - t0)\n"
    "            return len(v) == 3 and float(np.mean(v)) >= self._mds.thr\n")
rep("    def frame(f):\n        _, ms = f0(f)\n",
    "    def frame(f):\n"
    "        L_ = getattr(V, '_a30', None)\n"
    "        if L_ is not None and c.get('par_strip') and c['dino'] and L_.det is not None and L_.uc is not None and f.get('image') is not None and f['image'].shape[0] >= 100: L_._pre = L_.prestrip(f['image'])\n"
    "        _, ms = f0(f)\n")
open(p, 'w', encoding='utf-8', newline='').write(s.replace('\n', nl)); print('patched', p)
