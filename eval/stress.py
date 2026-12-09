"""Stress conditions (held-out robustness suite; DECISIONS #38): re-render every frame of a package under a different
lighting / weather / camera-mount / sensor condition, keeping INS, radar, truth and labels unchanged. The segmentation
is then re-run on the altered frames (GPU), so the rail mask, person class and blobs respond as they really would.

  dusk      brightness x0.35, gamma 1.4, blue tint, sensor noise sd 4
  night     brightness x0.10, headlight cone on the near track (x3.5 fading with height), noise sd 7, JPEG q75
  overcast  contrast x0.55 toward the frame mean, saturation x0.6
  fog       depth haze, visibility 800 m: t = exp(-3.912 Z / V), Z from the calibrated ground model per row
            (Z = 10572 / (v - 355.3); sky and rows above the horizon at 1500 m), airlight grey 205
  rain      light haze (V 4000 m), slanted streaks, blur sd 1.0
  glare     low sun: additive bloom centred above the horizon, contrast x0.8
  pitch     camera pitched 0.25 deg up relative to the calibration (content moves down 20 px)
  roll      camera rolled 1.5 deg relative to the calibration
  yaw       camera turned 0.5 deg left relative to the calibration (content moves right 41 px)
  blur_jpeg defocus/motion blur sd 1.2 and JPEG q50
The camera-mount conditions test an uncorrected calibration drift; the solution is not told about them.
Image-quality conditions (production-condition extension, DECISIONS #47; pre-registered 8 Dec 2026, run with
`QUALITY` as the condition list):
  lowres    downscaled to 640x360 (area) and back up (bilinear): half the resolution
  noise     sensor noise sd 12, JPEG q70
  jpeg20    JPEG quality 20 (heavy compression)
  overexp   gain x1.8 with clipping, gamma 0.8 (washed-out highlights)
  underexp  gain x0.4, noise sd 3 (no tint, unlike dusk)
  motion    linear motion blur, 11 px at 20 deg (vibration / speed)
  dirty     6 fixed brown, blurred, 50 % opaque blotches on the lens (radius 40-120 px), image blurred under them
  shake     per-frame random image shift, vertical sd 6 px and horizontal sd 3 px (mount vibration not in the calibration)
    python eval/stress.py <package_dir> <out_root> [cond ...]
"""
import os, shutil, sys
import cv2, numpy as np

F_RAIL, V_H, F_PX = 10572.0, 355.3, 4655.0
CONDS = ['dusk', 'night', 'overcast', 'fog', 'rain', 'glare', 'pitch', 'roll', 'yaw', 'blur_jpeg']
QUALITY = ['lowres', 'noise', 'jpeg20', 'overexp', 'underexp', 'motion', 'dirty', 'shake']


def depth_map(h, w):
    v = np.arange(h, dtype=np.float32)[:, None]
    Z = np.where(v > V_H + 2, F_RAIL / np.maximum(v - V_H, 1e-3), 1500.0)
    return np.repeat(np.minimum(Z, 1500.0), w, axis=1)


def apply(cond, img, rng, i):
    h, w = img.shape[:2]; x = img.astype(np.float32)
    q = 90
    if cond == 'dusk':
        x = 255 * (x * 0.35 / 255) ** 1.4; x[:, :, 0] *= 1.15; x[:, :, 2] *= 0.85; x += rng.normal(0, 4, x.shape)
    elif cond == 'night':
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        cone = np.clip((yy - V_H) / (h - V_H), 0, 1) ** 0.7 * np.exp(-((xx - w / 2) / (0.35 * w)) ** 2)
        x = x * (0.10 + 3.5 * 0.10 * cone)[:, :, None] + rng.normal(0, 7, x.shape); q = 75
    elif cond == 'overcast':
        m = x.mean(axis=(0, 1), keepdims=True); x = m + 0.55 * (x - m)
        g = x.mean(axis=2, keepdims=True); x = g + 0.6 * (x - g)
    elif cond in ('fog', 'rain'):
        V = 800.0 if cond == 'fog' else 4000.0
        t = np.exp(-3.912 * depth_map(h, w) / V)[:, :, None]
        x = x * t + 205.0 * (1 - t)
        if cond == 'rain':
            s = np.zeros((h, w), np.float32)
            for _ in range(500):
                x0, y0 = rng.integers(0, w), rng.integers(0, h); L = rng.integers(8, 22)
                cv2.line(s, (int(x0), int(y0)), (int(x0 + L * 0.25), int(y0 + L)), 1.0, 1)
            x = x * (1 - 0.25 * s[:, :, None]) + 230 * 0.25 * s[:, :, None]
            x = cv2.GaussianBlur(x, (0, 0), 1.0)
    elif cond == 'glare':
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        b = np.exp(-(((xx - 0.62 * w) / 260) ** 2 + ((yy - 120) / 200) ** 2))
        m = x.mean(); x = m + 0.8 * (x - m) + 190 * b[:, :, None]
    elif cond in ('pitch', 'roll', 'yaw'):
        if cond == 'pitch':
            M = np.float32([[1, 0, 0], [0, 1, F_PX * np.tan(np.radians(0.25))]])
        elif cond == 'yaw':
            M = np.float32([[1, 0, F_PX * np.tan(np.radians(0.5))], [0, 1, 0]])
        else:
            M = cv2.getRotationMatrix2D((w / 2, h / 2), 1.5, 1.0)
        x = cv2.warpAffine(x, M, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    elif cond == 'blur_jpeg':
        x = cv2.GaussianBlur(x, (0, 0), 1.2); q = 50
    elif cond == 'lowres':
        x = cv2.resize(cv2.resize(x, (w // 2, h // 2), interpolation=cv2.INTER_AREA), (w, h), interpolation=cv2.INTER_LINEAR)
    elif cond == 'noise':
        x = x + rng.normal(0, 12, x.shape); q = 70
    elif cond == 'jpeg20':
        q = 20
    elif cond == 'overexp':
        x = 255 * np.clip(x * 1.8 / 255, 0, 1) ** 0.8
    elif cond == 'underexp':
        x = x * 0.4 + rng.normal(0, 3, x.shape)
    elif cond == 'motion':
        k = np.zeros((11, 11), np.float32); c = 5; a = np.radians(20)
        cv2.line(k, (int(round(c - 5 * np.cos(a))), int(round(c - 5 * np.sin(a)))),
                 (int(round(c + 5 * np.cos(a))), int(round(c + 5 * np.sin(a)))), 1.0, 1)
        x = cv2.filter2D(x, -1, k / k.sum())
    elif cond == 'dirty':
        r2 = np.random.default_rng(99); m = np.zeros((h, w), np.float32)      # same blotches in every frame
        for _ in range(6):
            cv2.circle(m, (int(r2.integers(0, w)), int(r2.integers(int(0.3 * h), h))), int(r2.integers(40, 120)), 1.0, -1)
        m = cv2.GaussianBlur(m, (0, 0), 25)[:, :, None] * 0.5
        x = x * (1 - m) + cv2.GaussianBlur(x, (0, 0), 6) * m * 0.5 + np.array([40, 60, 80], np.float32) * m * 0.5
    elif cond == 'shake':
        M = np.float32([[1, 0, rng.normal(0, 3)], [0, 1, rng.normal(0, 6)]])
        x = cv2.warpAffine(x, M, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    else:
        raise ValueError(cond)
    return np.clip(x, 0, 255).astype(np.uint8), q


def make(pkg, out_root, cond):
    name = os.path.basename(os.path.normpath(pkg)) + '__' + cond
    out = os.path.join(out_root, name)
    shutil.rmtree(out, ignore_errors=True); os.makedirs(os.path.join(out, 'frames'))
    for f in os.listdir(pkg):
        if f not in ('frames', 'seg') and os.path.isfile(os.path.join(pkg, f)):
            shutil.copy(os.path.join(pkg, f), out)
    rng = np.random.default_rng(sum(map(ord, cond)))
    fs = sorted(os.listdir(os.path.join(pkg, 'frames')))
    for i, f in enumerate(fs):
        img = cv2.imread(os.path.join(pkg, 'frames', f))
        y, q = apply(cond, img, rng, i)
        cv2.imwrite(os.path.join(out, 'frames', f), y, [cv2.IMWRITE_JPEG_QUALITY, q])
    open(os.path.join(out, '.ready'), 'w').write('ok')
    print('wrote', out, len(fs), 'frames', flush=True)
    return out


if __name__ == '__main__':
    pkg, out_root = sys.argv[1:3]
    for c in (sys.argv[3:] or CONDS):
        make(pkg, out_root, c)
