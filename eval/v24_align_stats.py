"""v24 amendment A1.1: label-free image statistics of ride vs external frames (blur, noise, compression, exposure) and the
alignment parameters derived from them. Never reads labels.
    python eval/v24_align_stats.py --ride <frames dir> --ext <railgoerl24 frames dir> [--n 150] [--out eval/out/v24_align_stats.json]
Stats on the lower image half (ground), per frame: Laplacian variance of the grayscale; gradient energy ratio between 2 scales
(sharpness); noise sigma = 1.4826 * MAD of the (image - 3x3 median) residual over flat pixels (local gradient below the
25th percentile); mean and sd of luminance; JPEG quantisation mean (PIL; lower = better quality).
"""
import argparse, glob, json, os, random
import numpy as np, cv2
from PIL import Image


def stats(path):
    im = Image.open(path)
    q = im.quantization[0] if hasattr(im, 'quantization') and im.quantization else None
    g = np.asarray(im.convert('L'), np.float32)[360:, :]
    lap = float(cv2.Laplacian(g, cv2.CV_32F).var())
    g1 = cv2.GaussianBlur(g, (0, 0), 1.0); g2 = cv2.GaussianBlur(g, (0, 0), 2.0)
    grad = lambda x: float(np.mean(np.hypot(cv2.Sobel(x, cv2.CV_32F, 1, 0), cv2.Sobel(x, cv2.CV_32F, 0, 1))))
    sharp = grad(g) / max(grad(g2), 1e-6)
    med = cv2.medianBlur(g.astype(np.uint8), 3).astype(np.float32)
    res = g - med
    gm = np.hypot(cv2.Sobel(g1, cv2.CV_32F, 1, 0), cv2.Sobel(g1, cv2.CV_32F, 0, 1))
    flat = gm < np.percentile(gm, 25)
    sig = 1.4826 * float(np.median(np.abs(res[flat] - np.median(res[flat]))))
    return dict(lap=lap, sharp=sharp, noise=sig, mean=float(g.mean()), sd=float(g.std()), jpegq=float(np.mean(q)) if q else None)


def agg(files):
    S = [stats(f) for f in files]
    return {k: [float(np.median([s[k] for s in S if s[k] is not None])), float(np.std([s[k] for s in S if s[k] is not None]))] for k in S[0]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--ride', required=True); ap.add_argument('--ext', required=True); ap.add_argument('--n', type=int, default=150)
    ap.add_argument('--out', default='eval/out/v24_align_stats.json'); ap.add_argument('--seed', type=int, default=24)
    a = ap.parse_args()
    random.seed(a.seed)
    R = sorted(glob.glob(os.path.join(a.ride, '*.jpg'))); E = sorted(glob.glob(os.path.join(a.ext, '*.jpg')))
    r = agg(random.sample(R, min(a.n, len(R)))); e = agg(random.sample(E, min(a.n, len(E))))
    out = dict(ride=r, external=e, n=a.n)
    json.dump(out, open(a.out, 'w'), indent=1)
    for k in r:
        print(f'{k:7s} ride {r[k][0]:9.3f} (sd {r[k][1]:.3f})   external {e[k][0]:9.3f} (sd {e[k][1]:.3f})')


if __name__ == '__main__':
    main()
