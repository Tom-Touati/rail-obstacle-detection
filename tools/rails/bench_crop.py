"""Forward latency and agreement of a horizon-band crop (native resolution) vs the current full-frame pipeline.
Agreement is measured on rows 330-719 (all cues are read below the horizon, v_h ~ 320-360)."""
import argparse, glob, os, time
import numpy as np, torch
from PIL import Image
from transformers import AutoImageProcessor, Mask2FormerForUniversalSegmentation
MODEL = 'facebook/mask2former-swin-large-mapillary-vistas-semantic'; RAIL = 12; PERSON = (19, 20, 21, 22)
def run(model, mean, std, img, top, hh):
    x = torch.from_numpy(img[top:top + hh]).cuda().permute(2, 0, 1)[None].float()
    H, W = x.shape[2:]
    x = ((x - mean) / std).half()
    torch.cuda.synchronize(); t = time.perf_counter()
    with torch.no_grad():
        out = model(pixel_values=x)
        cls = out.class_queries_logits.float().softmax(-1)[..., :-1]
        masks = torch.nn.functional.interpolate(out.masks_queries_logits.float(), size=(H, W), mode='bilinear', align_corners=False).sigmoid()
        seg = torch.einsum('bqc,bqhw->bchw', cls, masks)[0]
        lab = seg.argmax(0).to(torch.uint8).cpu().numpy(); rail = (seg[RAIL].clamp(0, 1) * 255).round().to(torch.uint8).cpu().numpy()
    torch.cuda.synchronize(); return lab, rail, time.perf_counter() - t
def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--frames'); ap.add_argument('--n', type=int, default=30); a = ap.parse_args()
    fs = sorted(glob.glob(os.path.join(a.frames, '*.jpg'))); fs = fs[::max(1, len(fs) // a.n)][:a.n]
    fs += sorted(glob.glob(os.path.join(a.frames, '*.jpg')))[700:760:6]          # frames with the people at 100-400 m
    proc = AutoImageProcessor.from_pretrained(MODEL)
    model = Mask2FormerForUniversalSegmentation.from_pretrained(MODEL).cuda().eval().half()
    torch.backends.cudnn.benchmark = True
    mean = torch.tensor(proc.image_mean, device='cuda').view(1, 3, 1, 1) * 255; std = torch.tensor(proc.image_std, device='cuda').view(1, 3, 1, 1) * 255
    for top, hh in ((0, 720), (240, 480), (272, 448), (304, 416)):
        ts, al, ar, ap_ = [], [], [], []
        for i, f in enumerate(fs):
            img = np.array(Image.open(f).convert('RGB'))
            img_full = np.ascontiguousarray(img)
            # reference: full frame resized to 704x1280 by the HF processor (the live pipeline)
            inp = proc(images=img_full, size={'height': 704, 'width': 1280}, return_tensors='pt')
            with torch.no_grad():
                out = model(pixel_values=inp['pixel_values'].cuda().half())
                cls = out.class_queries_logits.float().softmax(-1)[..., :-1]
                m = torch.nn.functional.interpolate(out.masks_queries_logits.float(), size=(720, 1280), mode='bilinear', align_corners=False).sigmoid()
                seg = torch.einsum('bqc,bqhw->bchw', cls, m)[0]
                L0 = seg.argmax(0).to(torch.uint8).cpu().numpy(); R0 = (seg[RAIL] * 255).round().to(torch.uint8).cpu().numpy()
            lab, rail, t = run(model, mean, std, img, top, hh)
            L1 = np.zeros_like(L0); L1[top:top + hh] = lab; R1 = np.zeros_like(R0); R1[top:top + hh] = rail
            r = slice(330, 720)
            if i >= 2:
                ts.append(t); al.append((L0[r] == L1[r]).mean()); ar.append(((R0[r] >= 128) == (R1[r] >= 128)).mean())
                p0 = np.isin(L0[r], PERSON); p1 = np.isin(L1[r], PERSON)
                if p0.sum() > 20: ap_.append((p0 & p1).sum() / max(1, (p0 | p1).sum()))
        print(f'crop top={top:3d} h={hh}: fwd+post median {1000*np.median(ts):6.1f} ms p95 {1000*np.percentile(ts,95):6.1f} | '
              f'labels {np.mean(al):.4f} (min {np.min(al):.4f}) | rail {np.mean(ar):.5f} (min {np.min(ar):.5f}) | person IoU {np.mean(ap_) if ap_ else float("nan"):.3f} (n {len(ap_)})', flush=True)
if __name__ == '__main__':
    main()
