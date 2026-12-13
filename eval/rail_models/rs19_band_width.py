"""Label-free measurement of the RailSem19 segmenter's OWN rail-band width, made exactly as solution/band_width.json was made for the
Mapillary segmenter (eval/fit_band_width.py): ride frames 0-449 every 3rd, the solution's band follower (camera.FrameView, rail >= 128),
rows ~40-350 m, w(v) = f * W / Z + c fitted per frame, robust median over frames. Uses no labels, no evaluate.py.
Also writes the per-frame W for the Mapillary-free comparison. Output: eval/rail_models/rs19_band_width.json (a prepared artefact of v41j).
    RS19_M2F=~/night_p2/dl/m2f python rs19_band_width.py RIDE_PACKAGE_DIR"""
import os, sys, json, glob
import numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(REPO, 'solution_v26')); sys.path.insert(0, HERE)
import params as P
import camera
import rs19_seg
pk = sys.argv[1]
fr = sorted(glob.glob(os.path.join(pk, 'frames', '*.jpg')))
seg = rs19_seg.RS19Segmenter()
Ws, cs, res = [], [], []
for i in range(0, 450, 3):
    img = cv2.imread(fr[i]); lab, rail = seg(dict(image=img))
    v = camera.FrameView(lab, rail)
    rows = np.arange(int(P.V_H + P.F_TIMES_H / 350), int(P.V_H + P.F_TIMES_H / 40))
    ok = np.isfinite(v.width[rows]); rows = rows[ok]
    if len(rows) < 100: continue
    w = v.width[rows]; Z = P.F_TIMES_H / (rows - P.V_H)
    A = np.stack([P.F_PX / Z, np.ones_like(Z)], 1); coef, *_ = np.linalg.lstsq(A, w, rcond=None)
    Ws.append(coef[0]); cs.append(coef[1]); res.append(np.sqrt(np.mean((w - A @ coef) ** 2)))
W, c, r = float(np.median(Ws)), float(np.median(cs)), float(np.median(res))
out = dict(W_m=round(W, 4), c_px=round(c, 3), row_noise_px=round(r, 3), W_sd_over_frames=round(float(np.std(Ws)), 4), n_frames=len(Ws),
           W_q10_q90=[round(float(np.quantile(Ws, q)), 4) for q in (0.1, 0.9)], method=__doc__.strip(),
           licence='RailSem19 Mask2Former weights: CC BY-NC-SA 4.0 (non-commercial)')
json.dump(out, open(os.path.join(HERE, 'rs19_band_width.json'), 'w', encoding='utf-8'), indent=1); print(out)
