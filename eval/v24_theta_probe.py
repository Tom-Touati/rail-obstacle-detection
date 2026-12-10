"""v24 S2 constant theta (eval/out/v24_prereg.md section 1, S2): label-free random clear-track queries on the ride (seed 24,
40 per frame, hp log-uniform 8-160 px, hazards +-30 m skipped as in the v22 study); stores single-frame blob presence and
the stacked fills so theta can be chosen. Solution wrapper: run through inject.py with the dev cache, writes V24_PROBE_OUT.
    V24_STACK=1 V24_STACK_N=5 V24_PROBE_OUT=runs/probe_N5.npz PERCEPTION_DEV=1 PERCEPTION_SEG=cache:... python inject.py --solution eval/v24_theta_probe.py
"""
import json, os, sys
import numpy as np
PKG = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, os.path.join(PKG, 'solution_v24'))
import params as P  # noqa: E402
from perception import Perception as Base  # noqa: E402

HAZ = [o['s_label_m'] for o in json.load(open(os.path.join(PKG, 'eval', 'labels', 'objects.json'), encoding='utf-8'))['objects'] if o.get('hazard')]


class Perception(Base):
    def __init__(self):
        super().__init__()
        self.rng = np.random.RandomState(24)
        self.rec = []

    def on_frame(self, frame):
        rows = super().on_frame(frame)
        if not self.aug.buf or self.debug[-1].get('v_h') is None:
            return rows
        rec = self.aug.buf.pop()
        view, odo = rec['view'], rec['odo']
        for hp in np.exp(self.rng.uniform(np.log(8), np.log(160), 40)):
            Z = P.F_PX * P.PERSON_H_M / hp
            if any(abs(Z + odo - s) < 30.0 for s in HAZ) or view.row_of(Z) >= view.H - 2:
                continue
            cs = view.candidates(Z)
            ft, fp, n = self.aug.stacked_fill(view.row_of(Z), view.centre_at(view.row_of(Z))[0], hp, Z, odo, rec['t'], view)
            self.rec.append((hp, float(bool(cs)), float(any(c['person_frac'] >= 0.5 for c in cs)),
                             np.nan if ft is None else ft, np.nan if fp is None else fp, n))
        self.aug.buf.append(rec)
        if frame['index'] % 50 == 0 or True:
            np.save(os.environ['V24_PROBE_OUT'], np.array(self.rec))
        return rows
