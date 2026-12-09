"""Latency benchmark of the live segmenter (GPU server) and faster variants with the same model and weights.
Reports per-stage times and agreement with the current pipeline (labels, rail mask >= 128) on a frame sample.
    python bench_seg.py --frames ~/sub/frames --n 40
"""
import argparse, glob, os, time
import numpy as np, torch
from PIL import Image
from transformers import AutoImageProcessor, Mask2FormerForUniversalSegmentation

MODEL = 'facebook/mask2former-swin-large-mapillary-vistas-semantic'
RAIL = 12


def sync():
    torch.cuda.synchronize()


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--frames'); ap.add_argument('--n', type=int, default=40); a = ap.parse_args()
    fs = sorted(glob.glob(os.path.join(a.frames, '*.jpg')))
    fs = fs[::max(1, len(fs) // a.n)][:a.n]
    proc = AutoImageProcessor.from_pretrained(MODEL)
    model = Mask2FormerForUniversalSegmentation.from_pretrained(MODEL).cuda().eval().half()
    mean = torch.tensor(proc.image_mean, device='cuda').view(1, 3, 1, 1) * 255
    std = torch.tensor(proc.image_std, device='cuda').view(1, 3, 1, 1) * 255
    T = {k: [] for k in ('pre_hf', 'pre_gpu', 'fwd', 'post_full', 'post_low', 'total_cur', 'total_fast')}
    agree_l, agree_r = [], []
    for i, f in enumerate(fs):
        img = np.array(Image.open(f).convert('RGB')); H, W = img.shape[:2]
        # current pipeline
        sync(); t0 = time.perf_counter()
        inp = proc(images=img, size={'height': 704, 'width': 1280}, return_tensors='pt')
        pv = inp['pixel_values'].cuda().half(); sync(); t1 = time.perf_counter()
        with torch.no_grad():
            out = model(pixel_values=pv); sync(); t2 = time.perf_counter()
            cls = out.class_queries_logits.float().softmax(-1)[..., :-1]
            masks = torch.nn.functional.interpolate(out.masks_queries_logits.float(), size=(H, W), mode='bilinear',
                                                    align_corners=False).sigmoid()
            seg = torch.einsum('bqc,bqhw->bchw', cls, masks)[0]
            lab0 = seg.argmax(0).to(torch.uint8).cpu().numpy(); rail0 = (seg[RAIL].clamp(0, 1) * 255).round().to(torch.uint8).cpu().numpy()
            sync(); t3 = time.perf_counter()
        # fast pipeline: GPU preprocessing, mask combination at mask resolution, then upsample class scores (fp16)
        sync(); u0 = time.perf_counter()
        x = torch.from_numpy(img).cuda().permute(2, 0, 1)[None].float()
        x = torch.nn.functional.interpolate(x, size=(704, 1280), mode='bilinear', align_corners=False)
        x = ((x - mean) / std).half(); sync(); u1 = time.perf_counter()
        with torch.no_grad():
            out2 = model(pixel_values=x); sync(); u2 = time.perf_counter()
            cls2 = out2.class_queries_logits.softmax(-1)[..., :-1]
            seg_low = torch.einsum('bqc,bqhw->bchw', cls2, out2.masks_queries_logits.sigmoid())
            seg2 = torch.nn.functional.interpolate(seg_low, size=(H, W), mode='bilinear', align_corners=False)[0]
            lab1 = seg2.argmax(0).to(torch.uint8).cpu().numpy(); rail1 = (seg2[RAIL].float().clamp(0, 1) * 255).round().to(torch.uint8).cpu().numpy()
            sync(); u3 = time.perf_counter()
        if i >= 3:                                   # skip warm-up
            T['pre_hf'].append(t1 - t0); T['fwd'].append(t2 - t1); T['post_full'].append(t3 - t2); T['total_cur'].append(t3 - t0)
            T['pre_gpu'].append(u1 - u0); T['post_low'].append(u3 - u2); T['total_fast'].append(u3 - u0)
            agree_l.append((lab0 == lab1).mean()); agree_r.append(((rail0 >= 128) == (rail1 >= 128)).mean())
    for k, v in T.items():
        print(f'{k:11s} median {1000 * np.median(v):6.1f} ms  p95 {1000 * np.percentile(v, 95):6.1f} ms')
    print(f'label agreement fast vs current: mean {np.mean(agree_l):.5f} min {np.min(agree_l):.5f}')
    print(f'rail-mask agreement: mean {np.mean(agree_r):.5f} min {np.min(agree_r):.5f}')


if __name__ == '__main__':
    main()
