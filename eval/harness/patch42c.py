"""patch42c: v42 on the cleaned solution (clean/solution). Adds to harness/variants/all30.py three options (all off in DEF = v41j):
  mdsw       the switch word from the masked-DINOv3 in-rails score (variants/mdsw.py, rail_models/mdino_switch.npz): 'object on switch' once the
             mean of the scores of pictures j, j-2, j-4 reaches the artefact's threshold (else 'empty switch'; forward only, confidence untouched)
  mdsw_lag   the score of picture i runs in its own thread / CUDA stream and is read from picture i+1 on (j = the latest finished picture)
  par_strip  the strip + DINOv3 strip features of picture i (axis of picture i-1) run in their own thread / CUDA stream during core.on_frame
and to perception.py the v42p switches (env V42P=0 -> v41j).   python patch42c.py SOLUTION_DIR"""
import os, sys

d = sys.argv[1]


def patch(p, reps):
    s = open(p, encoding='utf-8', newline='').read(); nl = '\r\n' if '\r\n' in s else '\n'; s = s.replace('\r\n', '\n')
    for a, b in reps:
        assert s.count(a) == 1, (p, a[:70], s.count(a)); s = s.replace(a, b)
    open(p, 'w', encoding='utf-8', newline='').write(s.replace('\n', nl)); print('patched', p)


patch(os.path.join(d, 'harness', 'variants', 'all30.py'), [
    ("UP=0.6, DOWN=0.12,", "mdsw=False, mdsw_lag=False, par_strip=False, UP=0.6, DOWN=0.12,"),
    ("        self.store = Store30(store)\n",
     "        self.store = Store30(store)\n"
     "        if c_.get('mdsw'):                                          # v42: the switch scorer is loaded and warmed up here, not in a picture\n"
     "            from variants import mdsw\n"
     "            self.mds = mdsw.Scorer(); self.mds.warm(self.det.zc, P.F_FOOT / P.F_PX)\n"
     "\n"
     "    def prefetch(self, f):\n"
     "        \"\"\"par_strip: start this picture's strip + DINOv3 features (axis = the previous picture's) in a worker thread and CUDA stream\"\"\"\n"
     "        import torch\n"
     "        img = f.get('image'); uc = self.uc\n"
     "        if not self.c.get('par_strip') or uc is None or img is None or img.shape[0] < 100: return\n"
     "        if getattr(self, '_pool', None) is None:\n"
     "            import concurrent.futures as cf\n"
     "            self._pool = cf.ThreadPoolExecutor(1); self._sst = torch.cuda.Stream() if torch.cuda.is_available() else None\n"
     "        D, g, geo, dn, st_ = self.D, self.det.g, (self.det.v, self.det.s, self.det.nr), self.dn, self._sst\n"
     "        if st_ is not None: st_.wait_stream(torch.cuda.current_stream())\n"
     "\n"
     "        def run():\n"
     "            x = D.strip(img, uc, g, geo)\n"
     "            if st_ is None: return uc, x, dn(x), dn.F\n"
     "            with torch.cuda.stream(st_): A = dn(x)\n"
     "            st_.synchronize(); return uc, x, A, dn.F\n"
     "        self._pre = self._pool.submit(run)\n"
     "\n"
     "    def mdsw_on(self, T, odo):\n"
     "        \"\"\"v42: 'object on switch' when the mean of the in-rails masked-DINOv3 scores of pictures j, j-2, j-4 reaches the threshold; scored\n"
     "        only for an echo at a switch until its word is fixed. mdsw_lag: picture i's score is started now and read from picture i+1 on\"\"\"\n"
     "        k = self.k; d = T.__dict__.setdefault('mds', {}); cam = P.F_FOOT / P.F_PX; here = getattr(self, '_stk', None) == k\n"
     "        if self.c.get('mdsw_lag'):\n"
     "            q = T.__dict__.setdefault('mdq', {})\n"
     "            for kk in sorted(q):\n"
     "                if kk < k:\n"
     "                    s_ = q.pop(kk).result()\n"
     "                    if s_ is not None: d[kk] = s_\n"
     "            if here and k not in d and k not in q: q[k] = self.mds.submit(self.dn.F, self.det.zc, T.s - odo, cam)\n"
     "        elif here and k not in d:\n"
     "            s_ = self.mds.score(self.dn.F, self.det.zc, T.s - odo, cam)\n"
     "            if s_ is not None: d[k] = s_\n"
     "        j = max(d) if d else None; v = [d[x] for x in (j, j - 2, j - 4) if x in d] if j is not None else []\n"
     "        return len(v) == 3 and float(np.mean(v)) >= self.mds.thr\n"),
    ("        A = dn(D.strip(img, uc, self.det.g, (self.det.v, self.det.s, self.det.nr))); out = []",
     "        pre = self.__dict__.pop('_pre', None); pre = pre.result() if pre is not None else None\n"
     "        if pre is not None and pre[0] is uc: A = pre[2]; dn.F = pre[3]                # par_strip: computed while the core front end ran\n"
     "        else: A = dn(D.strip(img, uc, self.det.g, (self.det.v, self.det.s, self.det.nr)))\n"
     "        self._stk = self.k; out = []"),
    ("                    T.onw = T.onw or sum(list(T.fq)[-c['SW2_N']:]) >= c['SW2_K']",
     "                    T.onw = T.onw or (self.mdsw_on(T, odo) if c['mdsw'] else sum(list(T.fq)[-c['SW2_N']:]) >= c['SW2_K'])"),
])
patch(os.path.join(d, 'perception.py'), [
    ("        self.layer = all30.Layer()", "        v42p = os.environ.get('V42P', '1') == '1'          # v42p: masked-DINOv3 switch word, one picture behind, strip features during the core\n"
     "        self.layer = all30.Layer(dict(all30.DEF, mdsw=True, mdsw_lag=True, par_strip=True) if v42p else all30.DEF)"),
    ("        rows = self.layer.step(self.core, f, self.core.on_frame(f))", "        self.layer.prefetch(f)\n        rows = self.layer.step(self.core, f, self.core.on_frame(f))"),
])
