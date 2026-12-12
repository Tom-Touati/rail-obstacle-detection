"""Live entry point for inject.py: the final configuration v29_s6x as a submission would run it.
Real segmenter (segmenters.py 'band', fp16 on the GPU, in on_frame), rail tracking, CLIP naming live; no stored masks, no cache.
    python inject.py --solution eval/harness/live/perception_s6x.py --package <ride package> --out results.csv"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__)); H = os.path.dirname(HERE)
sys.path.insert(0, H)
os.environ.setdefault('HARNESS_THREADS', 'all')
from variants.v29_s6x import Variant  # noqa: E402
import segmenters as SG  # noqa: E402


class Perception:
    def __init__(self):
        V = Variant(); V.masks = None; V.load('none'); V.needs_image = True; V.start({})
        S = SG.Seg(**SG.CFGS['band']); V.p.seg = lambda f: S(f); self.V = V

    def on_ins(self, s): self.V.on_ins(s)
    def on_radar(self, r): self.V.on_radar(r)

    def on_frame(self, frame):
        f = dict(index=frame['index'], time_ms=frame['time_ms'], image=frame['image'], key=str(frame['index']), labels=None, rail=None)
        rows, _ = self.V.frame(f)
        return [dict(object_id=r['id'], **{'class': r['class']}, range_m=r['range_m'], confidence=r['confidence'], sources=r['sources'], **({'lateral_m': r['lateral_m']} if r.get('lateral_m') is not None else {})) for r in rows]
