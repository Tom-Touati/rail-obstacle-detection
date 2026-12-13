"""A variant = one file in this folder with a class `Variant`. It gets all INS and radar messages, then the warm-up pictures, then the burst.

    start(pk)            new recording: forget everything
    on_ins / on_radar    always called for every message up to the current picture
    frame(frame)         one picture -> (rows, {stage: ms}); frame = dict(index, time_ms, image(), labels, rail)
    warm(frame)          a picture before the burst; the rows are thrown away (override it if something cheaper will do)
SolutionVariant runs any solution_vXX folder unchanged. One variant per process: the folders share module names."""
import contextlib, glob, io, json, os, sys, time

import cv2
import numpy as np
if os.environ.get('HARNESS_THREADS') != 'all': cv2.setNumThreads(1)                           # one core per process: the harness runs several processes side by side

from common import REPO, sha


class SolutionVariant:
    name, folder, env = None, None, {}
    stages = {}                                    # stage -> ['module.Class.method', ...]; what is not named is 'rest'
    masks = None                                   # another image model: name of its stored masks (data/masks/<name>, segmenters.py); None = the solution's own

    def files(self):
        return [p for p in glob.glob(os.path.join(REPO, self.folder, '*')) if os.path.isfile(p)]

    def version(self):
        """changes whenever the code, its prepared files, its switches or its image model change: the key of the cache"""
        return f"{self.name}-{sha(self.files() + self.extra_files(), json.dumps([self.env, self.masks], sort_keys=True))[:12]}"

    def extra_files(self):
        return []

    def load(self, seg='none'):
        os.environ.update(self.env, PERCEPTION_SEG=seg); sys.path.insert(0, os.path.join(REPO, self.folder))
        with contextlib.redirect_stderr(io.StringIO()):
            import perception, params
        self.mod, self.P = perception, params; self.ms, self.depth = {}, []
        self.geo0 = {k: getattr(params, k) for k in ('F_PX', 'F_TIMES_H', 'F_FOOT', 'CAM_H', 'V_H', 'U_VP', 'BW_SLOPE', 'DRIFT_MIN_N', 'USE_PITCH_ROW')}
        for stage, names in self.stages.items():
            for n in names:
                self._time(stage, *n.rsplit('.', 2))
        return self

    def _time(self, stage, mod, cls, fn):
        C = getattr(__import__(mod), cls); f = getattr(C, fn)

        def g(*a, **k):
            self.depth.append(0.0); t = time.perf_counter()
            try:
                return f(*a, **k)
            finally:                               # own time only: what a named inner stage took is not counted twice
                d = 1e3 * (time.perf_counter() - t); inner = self.depth.pop(); self.ms[stage] = self.ms.get(stage, 0.0) + d - inner
                if self.depth: self.depth[-1] += d
        setattr(C, fn, g)

    def start(self, pk):
        for k, v in {**self.geo0, **pk.get('geometry', {})}.items():
            setattr(self.P, k, v)
        with contextlib.redirect_stderr(io.StringIO()):
            self.p = self.mod.Perception()
        if self.p.seg is None:                     # stored masks of the same network
            assert os.environ['PERCEPTION_SEG'] == 'none', 'the real network did not load (torch, transformers, torchvision, pillow?)'
            self.p.seg = lambda f: (f['labels'], f['rail'])
        if pk.get('anchor') and getattr(self.p, 'blob', None) is not None:      # outside recordings: other camera, no gyro
            import railblob
            self.p.blob.tm = railblob.TrackMap(tuple(pk['anchor'])); self.p.blob.on_ins = lambda s: None

    def on_ins(self, m): self.p.on_ins(m)
    def on_radar(self, m): self.p.on_radar(m)

    def frame(self, f):
        self.ms = {}; t = time.perf_counter(); rows = self.p.on_frame(f); tot = 1e3 * (time.perf_counter() - t); self.p.debug.clear()
        ms = {k: round(v, 2) for k, v in self.ms.items()}; ms['rest'] = round(tot - sum(self.ms.values()), 2); ms['total'] = round(tot, 2)
        return [dict(id=r['object_id'], range_m=float(r['range_m']), confidence=float(r['confidence']), sources=r['sources'], lateral_m=r.get('lateral_m'), **{'class': r['class']}) for r in rows], ms

    def warm(self, f): self.frame(f)


def read(fr, image=False, masks=None):
    g = lambda p: cv2.imread(p, cv2.IMREAD_GRAYSCALE) if p and os.path.exists(p) else None
    if masks:
        from common import DATA
        st = os.path.splitext(os.path.basename(fr['img']))[0]; d = dict(index=fr['i'], time_ms=fr['t'], labels=g(f'{DATA}/masks/{masks}/labels/{st}.png'), rail=g(f'{DATA}/masks/{masks}/rail/{st}.png'))
    else: d = dict(index=fr['i'], time_ms=fr['t'], labels=g(fr['lab']), rail=g(fr['rail']))
    d['key'] = os.path.splitext(os.path.basename(fr['img']))[0]
    if image:
        d['image'] = cv2.imread(fr['img']); d['image'] = cv2.resize(d['image'], (1280, 720)) if d['image'].shape[1] != 1280 else d['image']
    else: d['image'] = np.zeros((2, 2, 3), np.uint8)
    return d
