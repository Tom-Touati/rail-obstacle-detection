"""v42 = v41j with the masked-DINOv3 switch word (variants/v42.py). v41j = v41i (hybrid segmenter: RailSem19 whole frame without 'human', Mapillary far crop) with variant v41j (see variants/v41j.py) and the causal
camera-only output gate of eval/rail_models/fix_v41i.py (a camera-only row only after 5 frames = 1 s of its id, and only at >= 28 m, the bottom
image row). Study only (RailSem19 weights CC BY-NC-SA 4.0, non-commercial).
    python inject.py --solution eval/harness/live/perception_v42.py --package <ride> --out <folder>/results.csv"""
import os, sys
os.environ.setdefault('V30_VARIANT', 'v42'); os.environ.setdefault('RS19_HYBRID', '1'); os.environ.setdefault('RS19_NOHUMAN', '1'); os.environ.setdefault('RS19_KEEP', '1')      # RS19_KEEP (round 2): the RailSem19 'human' mask and rail-head class for variants/v41j
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), 'rail_models'))
from perception_v41e import Perception as _P  # noqa: E402
import fix_v41i  # noqa: E402


class Perception(_P):
    def __init__(self):
        super().__init__(); self._gate = fix_v41i.Gate() if os.environ.get('V41J_GATE', '1') == '1' else None

    def on_frame(self, frame):
        rows = super().on_frame(frame)
        return self._gate(rows) if self._gate is not None else rows
