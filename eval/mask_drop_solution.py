"""Unit test of D1 (prereg section 4): v22 with the segmentation of a random 10 % of the frames dropped (seed 3).
    PERCEPTION_DEV=1 PERCEPTION_SEG=cache:tools/rails/seg_m2f python inject.py --solution eval/mask_drop_solution.py --out runs/v22_drop10.csv
Every frame must still be answered (rows written, no exception) and the counters written to runs/v22_drop10.counts.json."""
import json, os, sys
import numpy as np
PKG = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, os.path.join(PKG, 'solution_v22'))
from perception import Perception as Base  # noqa: E402

DROP = set(np.random.default_rng(3).choice(778, 78, replace=False).tolist())


class Perception(Base):
    def __init__(self):
        super().__init__()
        inner = self.seg
        def seg(frame):
            if frame['index'] in DROP:
                raise RuntimeError('dropped segmentation (test)')
            return inner(frame)
        self.seg = seg
        self.frames = 0

    def on_frame(self, frame):
        self.frames += 1
        rows = super().on_frame(frame)
        json.dump(dict(frames=self.frames, failed=self.n_failed, filled=self.n_filled, profile_updates=self.profile.updates),
                  open(os.path.join(PKG, 'runs', 'v22_drop10.counts.json'), 'w'))
        return rows
