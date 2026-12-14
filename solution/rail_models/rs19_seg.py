"""Whole-frame segmenter: the RailSem19 Mask2Former (v41e), with its classes mapped to the Mapillary Vistas ids the core reads.
seg(frame) -> (labels uint8 in Mapillary class ids, rail uint8 0-255 = (P(rail) + P(rail track)) * 255).
Mapping: rail_raised_rail_embedded + tram_track_rail_track -> 12 Rail Track (the band), on_rails -> 58 On Rails, car_truck -> 55 Car, road 13,
sidewalk 15, construction_fence 3 Fence, pole/traffic light/sign 45 Pole, sky 27, vegetation 30, trackbed + background/terrain 29 Terrain,
human -> 29 (v41h2: RailSem19 'human' is not a person piece in the whole frame; only the far crop's Mapillary network names persons).
LAST keeps the 'human' argmax mask and the rail-head (class 3) probability of the last picture for the track layer (v41j round 2).
Weights: RS19_M2F (a local folder, or by default the Hugging Face id; revision and licence in solution/README.md)."""
import os
import sys

import numpy as np

RS2MAP = np.array([13, 15, 3, 12, 45, 27, 29, 12, 55, 58, 30, 29, 29], np.uint8)
RS_RAIL, RS_TRACK, RS_HUMAN = 3, 7, 6
MODEL = 'BhavanaMalla/Mask2Former_Finetuning_cityscapes_swin_railSem19_50epchs_1ptch_1024'
LAST = {}


class RS19Segmenter:
    def __init__(self):
        import torch
        from transformers import Mask2FormerForUniversalSegmentation
        self.torch = torch; self.dev = 'cuda' if torch.cuda.is_available() else 'cpu'
        m = Mask2FormerForUniversalSegmentation.from_pretrained(os.path.expanduser(os.environ.get('RS19_M2F', MODEL))).to(self.dev).eval()
        self.net = m.half() if self.dev == 'cuda' else m
        self.mean = torch.tensor([0.485, 0.456, 0.406], device=self.dev).view(1, 3, 1, 1)
        self.std = torch.tensor([0.229, 0.224, 0.225], device=self.dev).view(1, 3, 1, 1)
        self.lut = torch.tensor(RS2MAP, device=self.dev)
        print('[perception] segmenter: RailSem19 Mask2Former on %s' % self.dev, file=sys.stderr)

    def __call__(self, frame):
        torch = self.torch; F = torch.nn.functional; img = frame['image']; H, W = img.shape[:2]
        with torch.no_grad():
            x = torch.from_numpy(np.ascontiguousarray(img[:, :, ::-1])).to(self.dev).permute(2, 0, 1)[None].float() / 255.
            x = (x - self.mean) / self.std; ph = (32 - H % 32) % 32; pw = (32 - W % 32) % 32; x = F.pad(x, (0, pw, 0, ph))
            o = self.net(pixel_values=x.half() if self.dev == 'cuda' else x)
            cls = o.class_queries_logits.float().softmax(-1)[..., :-1]
            seg = torch.einsum('bqc,bqhw->bchw', cls, o.masks_queries_logits.float().sigmoid())     # at the masks' 1/4 resolution, then upsampled
            seg = F.interpolate(seg, size=x.shape[-2:], mode='bilinear', align_corners=False)[0, :, :H, :W]
            am = seg.argmax(0); labels = self.lut[am].cpu().numpy()
            rail = ((seg[RS_RAIL] + seg[RS_TRACK]).clamp(0, 1) * 255).round().to(torch.uint8).cpu().numpy()
            LAST.update(human=(am == RS_HUMAN).cpu().numpy(), railc=(seg[RS_RAIL].clamp(0, 1) * 255).round().to(torch.uint8).cpu().numpy(), n=LAST.get('n', 0) + 1)
        return labels, rail
