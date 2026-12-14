"""v25 far crop: a second camera pass on x4 upsampled crops around the foot point of each confirmed radar object 200-700 m ahead.
The Mapillary Mask2Former gives a person probability per source pixel of each crop; the track layer reads the newest crop maps (past[-1]) and the
person threshold (T, far25.json: eval/v25_make_table.py, fitted on the DEV half of the FAR set only). Causal: the crop position comes from the
radar track, the INS odometer and this picture's rail band."""
import json
import os
from collections import deque

import cv2
import numpy as np

import params as P
from camera import MODEL, _person_lut

HERE = os.path.dirname(os.path.abspath(__file__))
N, SC, FX, FY = 96, 4, 48, 70                     # crop in source px, upsampling, foot point in the crop
Z_MIN, Z_MAX, MAX_TRACKS = 200.0, 700.0, 4
HK = P.F_PX * P.PERSON_H_M


def boxmean(m, hp):
    """mean over the person box (0.35 hp x 0.9 hp) standing on each pixel"""
    w, h = max(1, int(round(.35 * hp)) | 1), max(2, int(round(.9 * hp)))
    return cv2.boxFilter(m.astype(np.float32), -1, (w, h), anchor=(w // 2, h - 1), borderType=cv2.BORDER_REPLICATE)


class CropNet:
    """The Mapillary Mask2Former on a batch of 384 x 384 crops -> person probability per source pixel (96 x 96)."""
    def __init__(self):
        import torch
        from transformers import AutoImageProcessor, Mask2FormerForUniversalSegmentation
        self.t = torch; self.dev = 'cuda' if torch.cuda.is_available() else 'cpu'
        pr = AutoImageProcessor.from_pretrained(MODEL); self.m = Mask2FormerForUniversalSegmentation.from_pretrained(MODEL).to(self.dev).eval()
        self.m = self.m.half() if self.dev == 'cuda' else self.m
        f = lambda v: torch.tensor(v).view(1, 3, 1, 1).to(self.dev)
        self.mean, self.std, self.p = f(pr.image_mean), f(pr.image_std), torch.tensor(_person_lut.astype(np.float32)).to(self.dev)

    def __call__(self, bgr):
        t = self.t; x = t.from_numpy(np.stack(bgr)[:, :, :, ::-1].copy()).to(self.dev).permute(0, 3, 1, 2).float() / 255; x = (x - self.mean) / self.std
        with t.no_grad():
            o = self.m(pixel_values=x.half() if self.dev == 'cuda' else x); c = o.class_queries_logits.float().softmax(-1)[..., :-1]
            s = t.einsum('bqc,bqhw->bchw', c, o.masks_queries_logits.float().sigmoid()); s = s / s.sum(1, keepdim=True).clamp(min=1e-6)
            return t.einsum('bchw,c->bhw', s, self.p[:s.shape[1]]).cpu().numpy()


class FarCrop:
    def __init__(self):
        self.T = json.load(open(os.path.join(HERE, 'far25.json'), encoding='utf-8')); self.net = CropNet(); self.past = deque(maxlen=self.T['frames'])

    def __call__(self, image, view, objs):
        """past[-1]['maps'] = {track id: (foot point (u, v) in the picture, person map 96 x 96)} for up to 4 confirmed tracks 200-700 m from the camera."""
        near = sorted((o for o in objs if o['confirmed'] and Z_MIN <= o['z_cam'] <= Z_MAX), key=lambda o: o['z_cam'])[:MAX_TRACKS]
        if not near:
            self.past.clear(); return
        maps, crops = {}, []
        for o in near:
            v = view.row_of(o['z_cam']); f = (view.centre_at(v)[0], v); M = np.array([[SC, 0, SC * (FX - f[0]) + (SC - 1) / 2], [0, SC, SC * (FY - f[1]) + (SC - 1) / 2]], float)
            crops.append(cv2.warpAffine(image, M, (N * SC, N * SC), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE))
            maps[o['tid']] = [f, None]
        for o, m in zip(near, self.net(crops)):
            maps[o['tid']][1] = m
        self.past.append(dict(maps=maps))
