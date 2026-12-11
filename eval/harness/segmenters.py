"""Image models for step 0 (real network, GPU). Same model and weights as the solution (Mask2Former Swin-L, Mapillary Vistas).
  full      the solution's own path (fp16 model, CPU resize), every row
  band      v17d / v20 path (branch feat/v20-realtime, DECISIONS #42): resize and normalise on the GPU, fp16 mask upsampling,
            only rows from `above` rows over the horizon down (our camera: resized row 192 as in v17d); cuDNN autotune
  narrow    band + only the middle `cols` columns around the rail's vanishing point (everything the cues read lies there)
Run:  python segmenters.py NAME OUTDIR PACKAGE...   writes OUTDIR/NAME/{labels,rail}/<stem>.png for every picture of the packages"""
import os, sys, time

import cv2
import numpy as np

MODEL = 'facebook/mask2former-swin-large-mapillary-vistas-semantic'
RAIL = 12
CFGS = {'band': dict(above=163, cols=None), 'narrow': dict(above=163, cols=768)}


class Seg:
    def __init__(self, above=163, cols=None, v_h=355.3, u_vp=670.3):
        import torch
        from transformers import AutoImageProcessor, Mask2FormerForUniversalSegmentation
        torch.backends.cudnn.benchmark = True; self.t = torch; self.dev = 'cuda'
        proc = AutoImageProcessor.from_pretrained(MODEL); self.model = Mask2FormerForUniversalSegmentation.from_pretrained(MODEL).to(self.dev).eval().half()
        self.mean = torch.tensor(proc.image_mean, device=self.dev).view(1, 3, 1, 1) * 255; self.std = torch.tensor(proc.image_std, device=self.dev).view(1, 3, 1, 1) * 255
        self.above, self.cols, self.v_h, self.u_vp = above, cols, v_h, u_vp

    def __call__(self, frame):
        t = self.t; img = frame['image']; H, W = img.shape[:2]
        x = t.from_numpy(np.ascontiguousarray(img[:, :, ::-1])).to(self.dev).permute(2, 0, 1)[None].float()
        x = t.nn.functional.interpolate(x, size=(704, 1280), mode='bilinear', align_corners=False, antialias=True); pv = (x - self.mean) / self.std
        top = max(0, int(round((self.v_h - self.above) * 704 / H)) // 32 * 32); o0 = int(round(top * H / 704)); c0, c1 = 0, W
        if self.cols:
            c0 = int(np.clip(round(self.u_vp - self.cols / 2), 0, W - self.cols)) // 32 * 32; c1 = c0 + self.cols
        pv = pv[:, :, top:, c0:c1]
        with t.no_grad():
            out = self.model(pixel_values=pv.half()); cls = out.class_queries_logits.float().softmax(-1)[..., :-1].half()
            m = t.nn.functional.interpolate(out.masks_queries_logits.half(), size=(H - o0, c1 - c0), mode='bilinear', align_corners=False).sigmoid()
            seg = t.einsum('bqc,bqhw->bchw', cls, m)[0].float()
            lab = np.zeros((H, W), np.uint8); rail = np.zeros((H, W), np.uint8)
            lab[o0:, c0:c1] = seg.argmax(0).to(t.uint8).cpu().numpy(); rail[o0:, c0:c1] = (seg[RAIL].clamp(0, 1) * 255).round().to(t.uint8).cpu().numpy()
        if c0 > 0 or c1 < W: lab[o0:, :c0] = 15; lab[o0:, c1:] = 15             # outside the columns: 'terrain' (background), never rail
        return lab, rail


if __name__ == '__main__':
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from common import package
    name, out = sys.argv[1:3]; done = set(); segs = {}; T = []
    for pn in sys.argv[3:]:
        pk = package(pn); g = pk.get('geometry', {}); key = (g.get('V_H', 355.3), g.get('U_VP', 670.3))
        if key not in segs: segs[key] = Seg(**CFGS[name], v_h=key[0], u_vp=key[1]) if not segs else segs[next(iter(segs))].__class__.__new__(Seg)
        s = segs[key]
        if not hasattr(s, 'model'): s.__dict__.update(segs[next(iter(segs))].__dict__); s.v_h, s.u_vp = key
        for fr in pk['frames']:
            st = os.path.splitext(os.path.basename(fr['img']))[0]
            if st in done or os.path.exists(f'{out}/{name}/rail/{st}.png'): continue
            done.add(st); im = cv2.imread(fr['img']); im = cv2.resize(im, (1280, 720)) if im.shape[1] != 1280 else im; a = time.perf_counter(); lab, rail = s(dict(image=im)); T.append(time.perf_counter() - a)
            for k, x in (('labels', lab), ('rail', rail)):
                os.makedirs(f'{out}/{name}/{k}', exist_ok=True); cv2.imwrite(f'{out}/{name}/{k}/{st}.png', x)
    print(name, len(done), 'pictures, median', round(1e3 * float(np.median(T)), 1), 'ms per picture (model only)')
