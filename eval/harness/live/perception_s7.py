"""Live entry point for inject.py: the step-7 configuration (variant named in FINAL) as a submission would run it.
Real segmenter (segmenters.py 'band', fp16 on the GPU, in on_frame), rail tracking, CLIP naming, clear-track memory and the step-7
confidence live; no stored masks, no cache.
results.csv has one confidence column (the row's 'something is there'); the class confidence and the milliseconds per stage of every
picture go to the side file LIVE_SIDE (default live_s7_side.jsonl next to the working folder), one line per picture.
    python inject.py --solution eval/harness/live/perception_s7.py --package <ride package> --out results.csv"""
import json
import time
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__)); H = os.path.dirname(HERE)
sys.path.insert(0, H)
os.environ.setdefault('HARNESS_THREADS', 'all')
import importlib  # noqa: E402
import segmenters as SG  # noqa: E402

FINAL = os.environ.get('S7_VARIANT', 'v29_s7k')


class Perception:
    def __init__(self):
        V = importlib.import_module('variants.' + FINAL).Variant(); V.masks = None; V.load('none'); V.needs_image = True; V.start({})
        S = SG.Seg(**SG.CFGS['band']); self.seg_ms = 0.0; self.V = V

        def seg(f):
            t = time.perf_counter(); m = S(f); self.seg_ms += 1e3 * (time.perf_counter() - t); return m
        V.p.seg = seg
        self.side = open(os.environ.get('LIVE_SIDE', 'live_s7_side.jsonl'), 'w', encoding='utf-8')

    def on_ins(self, s): self.V.on_ins(s)
    def on_radar(self, r): self.V.on_radar(r)

    def on_frame(self, frame):
        f = dict(index=frame['index'], time_ms=frame['time_ms'], image=frame['image'], key=str(frame['index']), labels=None, rail=None)
        self.seg_ms = 0.0; rows, ms = self.V.frame(f); ms = dict(ms, segmenter=round(self.seg_ms, 2)); ms['rest'] = round(ms.get('rest', 0.0) - self.seg_ms, 2)   # the segmenter runs inside the untimed rest
        self.side.write(json.dumps(dict(index=frame['index'], ms=ms, rows=[dict(id=r['id'], cls=r['class'], class_conf=r.get('class_conf'), conf=r['confidence']) for r in rows])) + '\n'); self.side.flush()
        return [dict(object_id=r['id'], **{'class': r['class']}, range_m=r['range_m'], confidence=r['confidence'], sources=r['sources'], **({'lateral_m': r['lateral_m']} if r.get('lateral_m') is not None else {})) for r in rows]
