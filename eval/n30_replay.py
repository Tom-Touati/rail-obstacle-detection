"""N30: replay of v25 + N9 on the ride without a GPU: cached whole-frame segmentation + the stored far-crop person maps (eval/v25_logged_perception.py), moved to
the crop position the horizon under test asks for. Never for a submission.
    N30_SLOPE=0|1 N9_SIZE=0|1 PERCEPTION_DEV=1 PERCEPTION_SEG=cache:<seg> V25_CROP=1 V25_STACK=1 N23_CROPS=<ride.npz> python <pkg>/inject.py --package <pkg> --solution eval/n30_replay.py --out x.csv"""
import atexit, json, os, sys
import cv2
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'solution_n30'))
import crop25
import params as P
from perception import Perception as _P
_z = np.load(os.environ['N23_CROPS']); _z = {k: _z[k] for k in ('time_ms', 'track', 'foot_u', 'foot_v', 'map')}
IX = {(int(t), int(k)): i for i, (t, k) in enumerate(zip(_z['time_ms'], _z['track']))}
MISS = [0, 0]; _call = crop25.FarCrop.__call__


class NoNet:
    def __init__(self, seg):
        pass


def call(self, image, view, objs, odo, t_exp, persons, shadow=None):
    near = sorted((o for o in objs if o['confirmed'] and crop25.Z_MIN <= o['z_cam'] <= crop25.Z_MAX), key=lambda o: o['z_cam'])[:crop25.MAX_TRACKS]

    def net(crops):
        out = []
        for o in near:
            MISS[1] += 1; i = IX.get((int(t_exp + P.FRAME_LATENCY_MS), o['tid']))
            if i is None:
                MISS[0] += 1; out.append(np.zeros((crop25.N, crop25.N), np.float32)); continue
            v = view.row_of(o['z_cam']); du, dv = view.centre_at(v)[0] - _z['foot_u'][i], v - _z['foot_v'][i]
            m = _z['map'][i].astype(np.float32)
            out.append(m if du == 0 and dv == 0 else cv2.warpAffine(m, np.float32([[1, 0, -du], [0, 1, -dv]]), m.shape[::-1], flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT))
        return out
    self.net = net
    return _call(self, image, view, objs, odo, t_exp, persons, shadow)


crop25.CropNet = NoNet; crop25.FarCrop.__call__ = call



class Perception(_P):
    def __init__(self):
        super().__init__()
        if os.environ.get('N23_DEBUG'):
            atexit.register(lambda: json.dump(dict(miss=MISS, frames=self.debug), open(os.environ['N23_DEBUG'], 'w', encoding='utf-8'), default=float))
