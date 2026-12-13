"""Submitted solution: v38e (see README.md). Entry point for inject.py:
    python inject.py --solution solution/perception.py --out results.csv
The pipeline is the v30 all-objects version harness/variants/all30.py with the v38e settings (harness/variants/v38e.py) on top of the
camera / radar / INS core in core/. Every number is a key of DEF in harness/variants/all30.py; A30_<KEY>=<value> overrides one for a run.
V30_VARIANT selects the variant module (default v38e; only v38e is shipped).
Side file LIVE_SIDE (default side.jsonl in the working folder), one line per picture: milliseconds per stage, and per row the scene context
that is NOT in the class (at_switch, span, evidence sums, the echo's id, what saw the thing in this picture)."""
import importlib, json, os, sys, time

HERE = os.path.dirname(os.path.abspath(__file__)); H = os.path.join(HERE, 'harness')
sys.path.insert(0, H)
os.environ.setdefault('HARNESS_THREADS', 'all')
os.environ.setdefault('DTXT_EAGER', '1')
FINAL = os.environ.get('V30_VARIANT', 'v38e')


class Perception:
    def __init__(self):
        V = importlib.import_module('variants.' + FINAL).Variant(); V.masks = None; V.load('m2f'); V.needs_image = True
        from variants import cache10
        cache10.install_live(); V.start({}); S = V.p.seg; self.seg_ms = 0.0; self.V = V; self.f = None

        def seg(f):
            t = time.perf_counter(); lab, rail = S(f); self.seg_ms += 1e3 * (time.perf_counter() - t)
            if self.f is not None: self.f['labels'], self.f['rail'] = lab, rail            # the strip detector reads this picture's rail mask (for the next picture's axis)
            return lab, rail
        V.p.seg = seg
        self.side = open(os.environ.get('LIVE_SIDE', 'side.jsonl'), 'w', encoding='utf-8')

    def on_ins(self, s): self.V.on_ins(s)
    def on_radar(self, r): self.V.on_radar(r)

    def on_frame(self, frame):
        f = dict(index=frame['index'], time_ms=frame['time_ms'], image=frame['image'], key=str(frame['index']), labels=None, rail=None); self.f = f
        self.seg_ms = 0.0; rows, ms = self.V.frame(f); ms = dict(ms, segmenter=round(self.seg_ms, 2)); ms['rest'] = round(ms.get('rest', 0.0) - self.seg_ms, 2)
        self.side.write(json.dumps(dict(index=frame['index'], ms=ms, rows=[dict(id=r['id'], cls=r['class'], conf=r['confidence'], **r.get('_ctx', {})) for r in rows])) + '\n'); self.side.flush()
        return [dict(object_id=r['id'], **{'class': r['class']}, range_m=r['range_m'], confidence=r['confidence'], sources=r['sources'], **({'lateral_m': r['lateral_m']} if r.get('lateral_m') is not None else {})) for r in rows]
