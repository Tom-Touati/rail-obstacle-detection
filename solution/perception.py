"""Submitted solution: v41j (round 2) = v38i with the hybrid segmenter (see README.md). Entry point for inject.py:
    python inject.py --solution solution/perception.py --out results.csv
The pipeline is the v30 all-objects version harness/variants/all30.py with the v41j settings (harness/variants/v41j.py, built on v38i.py / v38f.py /
v38e.py) on top of the camera / radar / INS core in core/. The whole-frame segmenter is the RailSem19 Mask2Former (rail_models/rs19_seg.py, classes
mapped to the Mapillary ids the pipeline reads); the 4x far crop keeps the Mapillary Mask2Former (its person map). Camera-only rows pass the causal
output gate of rail_models/fix_v41i.py (only after 5 pictures = 1 s of the same id, and only at >= 28 m, the bottom image row).
Every number is a key of DEF in harness/variants/all30.py; A30_<KEY>=<value> overrides one for a run. V30_VARIANT selects the variant module
(default v41j). RS19_WHOLE=1, RS19_HYBRID=1, RS19_NOHUMAN=1, RS19_KEEP=1 and V41J_GATE=1 are the defaults; set one to 0 to switch it off (README.md).
Side file LIVE_SIDE (default side.jsonl in the working folder), one line per picture: milliseconds per stage, and per row the scene context
that is NOT in the class (at_switch, span, evidence sums, the echo's id, what saw the thing in this picture)."""
import importlib, json, os, sys, time

HERE = os.path.dirname(os.path.abspath(__file__)); H = os.path.join(HERE, 'harness')
sys.path.insert(0, H); sys.path.insert(0, os.path.join(HERE, 'rail_models'))
os.environ.setdefault('HARNESS_THREADS', 'all')
os.environ.setdefault('DTXT_EAGER', '1')
os.environ.setdefault('RS19_HYBRID', '1'); os.environ.setdefault('RS19_NOHUMAN', '1'); os.environ.setdefault('RS19_KEEP', '1')      # read by rs19_seg at import
FINAL = os.environ.get('V30_VARIANT', 'v41j')
import rs19_seg  # noqa: E402
import fix_v41i  # noqa: E402
from variants import base  # noqa: E402

_load = base.SolutionVariant.load


def _load_rs19(self, seg='none'):               # after the solution's modules are imported, its camera.M2FSegmenter becomes the RailSem19 one
    r = _load(self, seg); cam = sys.modules['camera']; cam.M2FSegmenter = rs19_seg.RS19Segmenter
    if os.environ.get('RS19_HYBRID') != '1': cam._person_lut[6] = True                     # the far crop's person weight of RailSem19 'human' (Mapillary 6 = Wall never occurs in the mapped labels)
    return r


if os.environ.get('RS19_WHOLE', '1') == '1': base.SolutionVariant.load = _load_rs19     # RS19_WHOLE=0: the Mapillary network on the whole frame again (with V30_VARIANT=v38i V41J_GATE=0: v38i)


class _Saver:
    """RS19_SAVE=<dir> (off by default; no effect on the rows): writes the whole-frame segmenter's outputs of every picture in a background thread,
    <dir>/labels/<index:04d>_<time_ms>.png (Mapillary ids, the camera.CachedSegmenter format), rail/ (rail score 0-255), and with RS19_KEEP=1
    railc/ (RailSem19 rail-head probability 0-255) and human/ (RailSem19 'human' argmax, 0/255)."""
    def __init__(self, d):
        import queue, threading, cv2
        self.d, self.cv2, self.q = d, cv2, queue.Queue()
        for s in ('labels', 'rail', 'railc', 'human'): os.makedirs(os.path.join(d, s), exist_ok=True)
        threading.Thread(target=self._run, daemon=True).start(); import atexit; atexit.register(self.q.join)      # write the last pictures before exit

    def __call__(self, f, lab, rail, last):
        m = dict(labels=lab, rail=rail)
        if 'railc' in last: m.update(railc=last['railc'], human=last['human'].astype('uint8') * 255)
        self.q.put(('%04d_%d' % (f['index'], f['time_ms']), m))

    def _run(self):
        while True:
            stem, m = self.q.get()
            for k, a in m.items(): self.cv2.imwrite(os.path.join(self.d, k, stem + '.png'), a)
            self.q.task_done()


class Perception:
    def __init__(self):
        V = importlib.import_module('variants.' + FINAL).Variant(); V.masks = None; V.load('m2f'); V.needs_image = True
        from variants import cache10
        cache10.install_live(); V.start({}); S = V.p.seg; self.seg_ms = 0.0; self.V = V; self.f = None

        save = _Saver(os.environ['RS19_SAVE']) if os.environ.get('RS19_SAVE') else None

        def seg(f):
            t = time.perf_counter(); lab, rail = S(f); self.seg_ms += 1e3 * (time.perf_counter() - t)
            if save is not None and self.f is not None: save(self.f, lab, rail, rs19_seg.LAST)
            if self.f is not None: self.f['labels'], self.f['rail'] = lab, rail            # the strip detector reads this picture's rail mask (for the next picture's axis)
            return lab, rail
        V.p.seg = seg
        self.side = open(os.environ.get('LIVE_SIDE', 'side.jsonl'), 'w', encoding='utf-8')
        self._gate = fix_v41i.Gate() if os.environ.get('V41J_GATE', '1') == '1' else None

    def on_ins(self, s): self.V.on_ins(s)
    def on_radar(self, r): self.V.on_radar(r)

    def on_frame(self, frame):
        f = dict(index=frame['index'], time_ms=frame['time_ms'], image=frame['image'], key=str(frame['index']), labels=None, rail=None); self.f = f
        self.seg_ms = 0.0; rows, ms = self.V.frame(f); ms = dict(ms, segmenter=round(self.seg_ms, 2)); ms['rest'] = round(ms.get('rest', 0.0) - self.seg_ms, 2)
        self.side.write(json.dumps(dict(index=frame['index'], ms=ms, rows=[dict(id=r['id'], cls=r['class'], conf=r['confidence'], **r.get('_ctx', {})) for r in rows])) + '\n'); self.side.flush()
        rows = [dict(object_id=r['id'], **{'class': r['class']}, range_m=r['range_m'], confidence=r['confidence'], sources=r['sources'], **({'lateral_m': r['lateral_m']} if r.get('lateral_m') is not None else {})) for r in rows]
        return self._gate(rows) if self._gate is not None else rows
