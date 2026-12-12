"""Live entry point for inject.py: v29_s10bh (own whole-frame segmenter pass + far crop + order rule + hold + switch class) as a submission would
run it: the solution's real segmenter on every picture, the far crop's network live (person and rail map of one forward pass), CLIP live;
no stored masks, no cache. Side file LIVE_SIDE (default live_s10_side.jsonl): class confidence and milliseconds per stage of every picture.
Another variant of the same family: S10_VARIANT=...
    python inject.py --solution eval/harness/live/perception_s10.py --package <ride package> --out results.csv"""
import importlib, json, os, sys, time

HERE = os.path.dirname(os.path.abspath(__file__)); H = os.path.dirname(HERE)
sys.path.insert(0, H)
os.environ.setdefault('HARNESS_THREADS', 'all')
FINAL = os.environ.get('S10_VARIANT', 'v29_s10bh')


class Perception:
    def __init__(self):
        V = importlib.import_module('variants.' + FINAL).Variant(); V.load('m2f'); V.needs_image = True
        from variants import cache10
        cache10.install_live(); V.start({}); S = V.p.seg; self.seg_ms = 0.0; self.V = V; self.f = None

        def seg(f):
            t = time.perf_counter(); lab, rail = S(f); self.seg_ms += 1e3 * (time.perf_counter() - t)
            if self.f is not None: self.f['labels'], self.f['rail'] = lab, rail            # the steps after the solution (switch map, naming) read this picture's mask from the frame
            return lab, rail
        V.p.seg = seg
        self.side = open(os.environ.get('LIVE_SIDE', 'live_s10_side.jsonl'), 'w', encoding='utf-8')

    def on_ins(self, s): self.V.on_ins(s)
    def on_radar(self, r): self.V.on_radar(r)

    def on_frame(self, frame):
        f = dict(index=frame['index'], time_ms=frame['time_ms'], image=frame['image'], key=str(frame['index']), labels=None, rail=None); self.f = f
        self.seg_ms = 0.0; rows, ms = self.V.frame(f); ms = dict(ms, segmenter=round(self.seg_ms, 2)); ms['rest'] = round(ms.get('rest', 0.0) - self.seg_ms, 2)
        self.side.write(json.dumps(dict(index=frame['index'], ms=ms, rows=[dict(id=r['id'], cls=r['class'], class_conf=r.get('class_conf'), conf=r['confidence']) for r in rows])) + '\n'); self.side.flush()
        return [dict(object_id=r['id'], **{'class': r['class']}, range_m=r['range_m'], confidence=r['confidence'], sources=r['sources'], **({'lateral_m': r['lateral_m']} if r.get('lateral_m') is not None else {})) for r in rows]
