"""v24 amendment A1.1: make external frames statistically comparable to the ride, label-free.
Steps (parameters derived from image statistics only, v24_align_stats.stats, 120 random ride frames vs 120 external):
  1. blur sigma_b (grid) so that the external noise sigma and Laplacian variance of the lower half match the ride's (minimum of
     |ln noise ratio| + |ln lap ratio|); a noisier, slightly sharper external image is smoothed, never noised up;
  2. luminance: per frame, a gain and offset on the grayscale-equivalent so that the lower-half mean and sd equal the ride's
     median (applied to all channels, same gain/offset);
  3. compression: the external JPEG is coarser than the ride's (quantisation mean 9.25 vs 5.77), so it is not recompressed
     lower; written at quality 95 (adds no visible loss).
The pixel scale needs no resampling for a per-pixel-size comparison (a person of hp px is hp px in either camera); the equivalent
ride range is Z_ride = Z_ext * 4655 / f_ext (reported, not applied).
    python eval/v24_align_apply.py --ride <ride frames> --ext <railgoerl24 frames> --out <dir> [--stems <file with stems>]
"""
import argparse, glob, json, os, random, sys
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from v24_align_stats import stats


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--ride', required=True); ap.add_argument('--ext', required=True); ap.add_argument('--out', required=True)
    ap.add_argument('--stems'); ap.add_argument('--n', type=int, default=120); ap.add_argument('--seed', type=int, default=24)
    a = ap.parse_args()
    random.seed(a.seed)
    R = sorted(glob.glob(os.path.join(a.ride, '*.jpg'))); E = sorted(glob.glob(os.path.join(a.ext, '*.jpg')))
    rs = [stats(f) for f in random.sample(R, a.n)]; es = random.sample(E, a.n)
    med = lambda S, k: float(np.median([s[k] for s in S]))
    tgt = {k: med(rs, k) for k in ('lap', 'noise', 'mean', 'sd')}
    best = None
    for sb in (0.0, 0.2, 0.3, 0.4, 0.5, 0.7):
        S = []
        for f in es[:40]:
            img = cv2.imread(f)
            if sb > 0:
                img = cv2.GaussianBlur(img, (0, 0), sb)
            cv2.imwrite('/tmp/_a.jpg' if os.name != 'nt' else 'tmp_a.jpg', img, [cv2.IMWRITE_JPEG_QUALITY, 95])
            S.append(stats('/tmp/_a.jpg' if os.name != 'nt' else 'tmp_a.jpg'))
        c = abs(np.log(med(S, 'noise') / tgt['noise'])) + abs(np.log(med(S, 'lap') / tgt['lap']))
        print(f'sigma_b {sb}: noise {med(S, "noise"):.2f} lap {med(S, "lap"):.0f}  cost {c:.3f}')
        if best is None or c < best[0]:
            best = (c, sb)
    sb = best[1]
    print('chosen sigma_b', sb, 'targets', tgt)
    os.makedirs(a.out, exist_ok=True)
    stems = None if not a.stems else set(open(a.stems).read().split())
    n = 0
    for f in E:
        stem = os.path.splitext(os.path.basename(f))[0]
        if stems is not None and stem not in stems:
            continue
        img = cv2.imread(f)
        if sb > 0:
            img = cv2.GaussianBlur(img, (0, 0), sb)
        g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)[360:, :].astype(np.float32)
        gain = tgt['sd'] / max(float(g.std()), 1.0)
        off = tgt['mean'] - gain * float(g.mean())
        img = np.clip(img.astype(np.float32) * gain + off, 0, 255).astype(np.uint8)
        cv2.imwrite(os.path.join(a.out, stem + '.jpg'), img, [cv2.IMWRITE_JPEG_QUALITY, 95])
        n += 1
    json.dump(dict(sigma_b=sb, targets=tgt, frames=n), open(os.path.join(a.out, 'align_params.json'), 'w'))
    print('wrote', n)


if __name__ == '__main__':
    main()
