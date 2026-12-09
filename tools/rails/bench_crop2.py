"""Band crop AFTER the live preprocessing (HF processor to 704x1280, then rows top..704 of the resized tensor):
same scale as the live pipeline. Latency and agreement on original rows 330-719 vs the full live pipeline."""
import argparse, glob, os, time
import numpy as np, torch
from PIL import Image
from transformers import AutoImageProcessor, Mask2FormerForUniversalSegmentation
MODEL = 'facebook/mask2former-swin-large-mapillary-vistas-semantic'; RAIL = 12; PERSON = (19, 20, 21, 22)
def post(out, H, W):
    cls = out.class_queries_logits.float().softmax(-1)[..., :-1]
    m = torch.nn.functional.interpolate(out.masks_queries_logits.float(), size=(H, W), mode='bilinear', align_corners=False).sigmoid()
    seg = torch.einsum('bqc,bqhw->bchw', cls, m)[0]
    return seg.argmax(0).to(torch.uint8).cpu().numpy(), (seg[RAIL].clamp(0, 1) * 255).round().to(torch.uint8).cpu().numpy()
def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--frames'); ap.add_argument('--n', type=int, default=30); a = ap.parse_args()
    allf = sorted(glob.glob(os.path.join(a.frames, '*.jpg'))); fs = allf[::max(1, len(allf) // a.n)][:a.n] + allf[700:760:6]
    proc = AutoImageProcessor.from_pretrained(MODEL)
    model = Mask2FormerForUniversalSegmentation.from_pretrained(MODEL).cuda().eval().half()
    for top in (192, 256, 288):
        ts, al, ar, ap_ = [], [], [], []
        for i, f in enumerate(fs):
            img = np.array(Image.open(f).convert('RGB'))
            pv = proc(images=img, size={'height': 704, 'width': 1280}, return_tensors='pt')['pixel_values'].cuda().half()
            with torch.no_grad():
                L0, R0 = post(model(pixel_values=pv), 720, 1280)
                torch.cuda.synchronize(); t = time.perf_counter()
                o0 = int(round(top * 720 / 704))
                L1c, R1c = post(model(pixel_values=pv[:, :, top:704]), 720 - o0, 1280)
                torch.cuda.synchronize(); ts.append(time.perf_counter() - t)
            L1 = np.zeros_like(L0); L1[o0:] = L1c; R1 = np.zeros_like(R0); R1[o0:] = R1c
            r = slice(330, 720)
            al.append((L0[r] == L1[r]).mean()); ar.append(((R0[r] >= 128) == (R1[r] >= 128)).mean())
            p0 = np.isin(L0[r], PERSON); p1 = np.isin(L1[r], PERSON)
            if p0.sum() > 20: ap_.append((p0 & p1).sum() / max(1, (p0 | p1).sum()))
        ts = ts[2:]
        print(f'top={top} rows {704-top}: fwd+post median {1000*np.median(ts):6.1f} ms | labels {np.mean(al):.4f} (min {np.min(al):.4f}) | '
              f'rail {np.mean(ar):.5f} (min {np.min(ar):.5f}) | person IoU {np.mean(ap_):.3f} (n {len(ap_)})', flush=True)
if __name__ == '__main__':
    main()
