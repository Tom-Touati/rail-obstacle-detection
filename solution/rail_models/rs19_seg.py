"""Drop-in replacement of the solution's Mapillary Mask2Former (camera.M2FSegmenter) by the RailSem19 Mask2Former (exp/rail-models, v41e).
Same call: seg(frame) -> (labels uint8 in MAPILLARY class ids, rail uint8 0-255). RailSem19 classes mapped to the Mapillary ids the pipeline reads:
human -> 19 Person, rail_raised_rail_embedded + tram_track_rail_track -> 12 Rail Track (the band), on_rails -> 58 On Rails, car_truck -> 55 Car,
road 13, sidewalk 15, construction_fence 3 Fence, pole/traffic light/sign 45 Pole, sky 27, vegetation 30, trackbed + background/terrain 29 Terrain.
rail = (P(rail) + P(rail track)) * 255.
The far crop (crop25) runs the model on its own and weights class probabilities by camera._person_lut[:13]: v41e also sets index 6 (RailSem19
"human"; Mapillary 6 = Wall never occurs in the mapped label map) in that table. Weights: RS19_M2F (a local folder, or by default the Hugging Face id; revision and licence in solution/README.md)."""
import os, sys
import numpy as np

RS2MAP = np.array([13, 15, 3, 12, 45, 27, 19, 12, 55, 58, 30, 29, 29], np.uint8)
RS_RAIL, RS_TRACK, RS_HUMAN = 3, 7, 6
KEEP = os.environ.get('RS19_KEEP') == '1'   # v41j round 2: keep the 'human' argmax mask and the rail-head (class 3) probability of the last picture in LAST
LAST = {}
FAST = os.environ.get('RS19_FAST', '1') == '1'   # low-resolution einsum (default); 0 = upsample the 100 query masks first, as the Mapillary segmenter does


class RS19Segmenter:
    def __init__(self):
        import torch
        from transformers import Mask2FormerForUniversalSegmentation
        self.torch = torch; self.dev = 'cuda' if torch.cuda.is_available() else 'cpu'
        m = Mask2FormerForUniversalSegmentation.from_pretrained(os.path.expanduser(os.environ.get('RS19_M2F', 'BhavanaMalla/Mask2Former_Finetuning_cityscapes_swin_railSem19_50epchs_1ptch_1024'))).to(self.dev).eval()
        self.net = m.half() if self.dev == 'cuda' else m
        if os.environ.get('RS19_HYBRID') != '1': self.model = self.net      # hybrid: no .model, so the far crop (crop25) loads the Mapillary network itself
        self.mean = torch.tensor([0.485, 0.456, 0.406], device=self.dev).view(1, 3, 1, 1); self.std = torch.tensor([0.229, 0.224, 0.225], device=self.dev).view(1, 3, 1, 1)
        lut = RS2MAP.copy()
        if os.environ.get('RS19_NOHUMAN') == '1': lut[6] = 29        # v41h2: RailSem19 'human' is not a person piece in the whole frame (only the far crop's Mapillary names persons)
        self.lut = torch.tensor(lut, device=self.dev)
        import types; self.proc = types.SimpleNamespace(image_mean=[0.485, 0.456, 0.406], image_std=[0.229, 0.224, 0.225])   # the far crop (crop25) runs self.model itself
        print('[perception] segmenter: RailSem19 Mask2Former on %s' % self.dev, file=sys.stderr)

    def __call__(self, frame):
        torch = self.torch; F = torch.nn.functional; img = frame['image']; H, W = img.shape[:2]
        with torch.no_grad():
            x = torch.from_numpy(np.ascontiguousarray(img[:, :, ::-1])).to(self.dev).permute(2, 0, 1)[None].float() / 255.
            x = (x - self.mean) / self.std; ph = (32 - H % 32) % 32; pw = (32 - W % 32) % 32; x = F.pad(x, (0, pw, 0, ph))
            o = self.net(pixel_values=x.half() if self.dev == 'cuda' else x)
            cls = o.class_queries_logits.float().softmax(-1)[..., :-1]
            if FAST:                                                         # einsum at the masks' 1/4 resolution (13 classes), then upsample the 13 maps
                seg = torch.einsum('bqc,bqhw->bchw', cls, o.masks_queries_logits.float().sigmoid())
                seg = F.interpolate(seg, size=x.shape[-2:], mode='bilinear', align_corners=False)[0, :, :H, :W]
            else:
                mk = F.interpolate(o.masks_queries_logits.float(), size=x.shape[-2:], mode='bilinear', align_corners=False)[..., :H, :W].sigmoid()
                seg = torch.einsum('bqc,bqhw->bchw', cls, mk)[0]
            am = seg.argmax(0); labels = self.lut[am].cpu().numpy()
            rail = ((seg[RS_RAIL] + seg[RS_TRACK]).clamp(0, 1) * 255).round().to(torch.uint8).cpu().numpy()
            if KEEP:                                                         # v41j round 2: RailSem19 'human' pieces and the rail-head class kept for the variant
                LAST.update(human=(am == RS_HUMAN).cpu().numpy(), railc=(seg[RS_RAIL].clamp(0, 1) * 255).round().to(torch.uint8).cpu().numpy(), n=LAST.get('n', 0) + 1)
        return labels, rail
