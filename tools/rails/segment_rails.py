#!/usr/bin/env python3
"""Run a pretrained Mask2Former (Mapillary Vistas, semantic) on every frame and save, per frame:

    <out>/labels/<frame>.png      uint8 class id per pixel (argmax over the Vistas classes)
    <out>/rail/<frame>.png        uint8 0-255 score of the 'rail track' class per pixel
    <out>/classes.json            id -> class name, the rail class id, model and settings

    python segment_rails.py --frames frames --out seg_m2f [--every 1] [--scale 1.0]

Offline exploration only (needs torch + transformers + a GPU to be quick). Reads only the frames.
"""
import argparse
import glob
import json
import os
import time

import numpy as np
import torch
from PIL import Image
from transformers import AutoImageProcessor, Mask2FormerForUniversalSegmentation

MODEL = 'facebook/mask2former-swin-large-mapillary-vistas-semantic'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--frames', default='frames')
    ap.add_argument('--out', default='seg_m2f')
    ap.add_argument('--every', type=int, default=1, help='process every n-th frame')
    ap.add_argument('--scale', type=float, default=1.0, help='input scale relative to 1280x720 (1.0 = native)')
    ap.add_argument('--limit', type=int, default=0, help='stop after this many frames (0 = all)')
    a = ap.parse_args()

    dev = 'cuda' if torch.cuda.is_available() else 'cpu'
    proc = AutoImageProcessor.from_pretrained(MODEL)
    model = Mask2FormerForUniversalSegmentation.from_pretrained(MODEL).to(dev).eval()
    if dev == 'cuda':
        model = model.half()
    id2label = {int(k): v for k, v in model.config.id2label.items()}
    rail_ids = [k for k, v in id2label.items() if v.lower() == 'rail track']
    if not rail_ids:
        raise SystemExit('no "Rail Track" class in this model')
    rail_id = rail_ids[0]
    print('rail class:', rail_id, id2label[rail_id])

    os.makedirs(os.path.join(a.out, 'labels'), exist_ok=True)
    os.makedirs(os.path.join(a.out, 'rail'), exist_ok=True)
    files = sorted(glob.glob(os.path.join(a.frames, '*.jpg')))[::a.every]
    if a.limit:
        files = files[:a.limit]
    H, W = 720, 1280
    h_in, w_in = int(round(H * a.scale / 32) * 32), int(round(W * a.scale / 32) * 32)
    json.dump({'model': MODEL, 'id2label': id2label, 'rail_id': rail_id, 'input_hw': [h_in, w_in], 'every': a.every},
              open(os.path.join(a.out, 'classes.json'), 'w'), indent=1)
    t_start = time.time()
    for n, f in enumerate(files):
        img = Image.open(f).convert('RGB')
        inp = proc(images=img, size={'height': h_in, 'width': w_in}, return_tensors='pt')
        pv = inp['pixel_values'].to(dev)
        with torch.no_grad():
            out = model(pixel_values=pv.half() if dev == 'cuda' else pv)
            cls = out.class_queries_logits.float().softmax(-1)[..., :-1]          # B, Q, C (drop "no object")
            masks = out.masks_queries_logits.float()
            masks = torch.nn.functional.interpolate(masks, size=(H, W), mode='bilinear', align_corners=False).sigmoid()
            seg = torch.einsum('bqc,bqhw->bchw', cls, masks)[0]                  # C, H, W per-class score
            labels = seg.argmax(0).to(torch.uint8).cpu().numpy()
            rail = (seg[rail_id].clamp(0, 1) * 255).round().to(torch.uint8).cpu().numpy()
        stem = os.path.splitext(os.path.basename(f))[0]
        Image.fromarray(labels).save(os.path.join(a.out, 'labels', stem + '.png'), optimize=True)
        Image.fromarray(rail).save(os.path.join(a.out, 'rail', stem + '.png'), optimize=True)
        if n % 25 == 0:
            el = time.time() - t_start
            print(f'{n + 1}/{len(files)} {stem}  {el / (n + 1):.2f} s/frame  rail px {(labels == rail_id).sum()}', flush=True)
    print(f'done: {len(files)} frames in {time.time() - t_start:.0f} s')


if __name__ == '__main__':
    main()
