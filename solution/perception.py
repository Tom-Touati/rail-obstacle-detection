"""Solution v42p = the submitted v41j + the masked-DINOv3 switch word (one picture behind) + strip features during the core front end
(V42P=0 runs v41j exactly). Entry point for inject.py:
    python inject.py --solution solution/perception.py --out results.csv

core/ is the camera / radar / INS front end: radar tracks, the whole-frame RailSem19 segmenter (rail_models/rs19_seg.py), the 4x far
crop with the Mapillary Mask2Former, rail holes. The track layer harness/variants/all30.py reads its state and writes the rows (every
number is a key of all30.DEF). Camera-only rows pass the output gate of rail_models/fix_v41i.py."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, d) for d in ('core', 'rail_models', 'harness')]
import fix_v41i  # noqa: E402
import perception as core  # noqa: E402  (core/perception.py; inject.py loads this file under the name 'solution')
from variants import all30  # noqa: E402


class Perception:
    def __init__(self):
        v42p = os.environ.get('V42P', '1') == '1'          # v42p: masked-DINOv3 switch word, one picture behind, strip features during the core
        self.layer = all30.Layer(dict(all30.DEF, mdsw=True, mdsw_lag=True, par_strip=True) if v42p else all30.DEF)      # loads the strip detector and dino.txt before the core's networks (the submitted run's order)
        self.core = core.Perception()
        self.gate = fix_v41i.Gate()

    def on_ins(self, s): self.core.on_ins(s)
    def on_radar(self, r): self.core.on_radar(r)

    def on_frame(self, frame):
        f = dict(index=frame['index'], time_ms=frame['time_ms'], image=frame['image'], labels=None, rail=None)
        self.layer.prefetch(f)
        rows = self.layer.step(self.core, f, self.core.on_frame(f))
        rows = [dict(object_id=r['id'], **{'class': r['class']}, range_m=r['range_m'], confidence=r['confidence'], sources=r['sources'],
                     **({'lateral_m': r['lateral_m']} if r.get('lateral_m') is not None else {})) for r in rows]
        return self.gate(rows)
