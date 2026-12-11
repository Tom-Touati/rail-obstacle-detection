"""N10: run the far-crop solutions on the CPU. The network call is replaced by the person maps that v25's own runs stored
(eval/v25_logged_perception.py), looked up by frame time and radar track. Development only."""
import os
import cv2
import numpy as np


class CacheNet:
    table, foot, keys, feet, miss, hit, cut, lost = {}, {}, [], [], 0, 0, 0, set()

    def __init__(self, seg):
        pass

    @classmethod
    def load(cls, f):
        if f == 'none': return
        z = np.load(f); cls.foot = {}
        for i, (a, b) in enumerate(zip(z['time_ms'], z['track'])): cls.foot.setdefault(int(a), []).append((float(z['foot_u'][i]), float(z['foot_v'][i]), int(b)))
        m = z['map'].astype(np.float32)
        cls.table = {(int(a), int(b)): (m[i], float(z['score'][i]), float(z['term'][i])) for i, (a, b) in enumerate(zip(z['time_ms'], z['track']))}

    def __call__(self, crops):
        out = []
        for k, (u, v) in zip(self.keys, self.feet):
            e = CacheNet.table.get(k)
            if e is None and k[1] >= 90:                      # invented echo: cut its crop map from the stored map of the echo with the nearest foot row
                c = sorted((abs(v - b), v - b, u - a, t) for a, b, t in CacheNet.foot.get(k[0], []) if -20 <= v - b <= 15 and abs(u - a) < 20)
                if c:
                    _, dv, du, t = c[0]; CacheNet.cut += 1
                    out.append(cv2.warpAffine(CacheNet.table[(k[0], t)][0], np.array([[1, 0, -du], [0, 1, -dv]], float), (96, 96), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)); continue
                CacheNet.lost.add(k)
            CacheNet.miss += e is None; CacheNet.hit += e is not None
            out.append(e[0] if e is not None else np.zeros((96, 96), np.float32))
        return out


def install(crop25, P, f):
    """patch a crop25 module: cached maps instead of the network"""
    CacheNet.load(f); crop25.CropNet = CacheNet; call = crop25.FarCrop.__call__

    def wrapped(self, image, view, objs, odo, t_exp, persons, shadow=None):
        near = sorted((o for o in objs if o['confirmed'] and crop25.Z_MIN <= o['z_cam'] <= crop25.Z_MAX), key=lambda o: o['z_cam'])[:crop25.MAX_TRACKS]
        CacheNet.keys = [(int(t_exp + P.FRAME_LATENCY_MS), int(o['tid'])) for o in near]
        CacheNet.feet = [(view.centre_at(view.row_of(o['z_cam']))[0], view.row_of(o['z_cam'])) for o in near]
        return call(self, image, view, objs, odo, t_exp, persons, shadow)
    crop25.FarCrop.__call__ = wrapped
