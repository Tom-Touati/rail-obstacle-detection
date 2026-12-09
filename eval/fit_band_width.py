"""Calibrate the rail-band width model w(v) = f * W / Z + c (px) used to range ground points locally from the band
width (independent of grade and cab pitch). Frames 0-449, rows ~40-350 m, flat-ground Z from the calibration,
robust median over frames. Writes solution/band_width.json (artefact). Uses no labels."""
import os, sys, json, numpy as np
PKG = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, os.path.join(PKG, 'solution')); sys.path.insert(0, os.path.dirname(__file__))
import params as P
import fit_cue_llr as FC, label_crops as LC
Ws, cs, res = [], [], []
for i in range(0, 450, 3):
    _, t, f = LC.frames[i]; stem = os.path.splitext(os.path.basename(f))[0]
    v = FC.view_from(os.path.join(PKG, 'tools', 'rails', 'seg_m2f'), stem)
    rows = np.arange(int(P.V_H + P.F_TIMES_H / 350), int(P.V_H + P.F_TIMES_H / 40))
    ok = np.isfinite(v.width[rows]); rows = rows[ok]
    if len(rows) < 100: continue
    w = v.width[rows]; Z = P.F_TIMES_H / (rows - P.V_H)
    A = np.stack([P.F_PX / Z, np.ones_like(Z)], 1); coef, *_ = np.linalg.lstsq(A, w, rcond=None)
    Ws.append(coef[0]); cs.append(coef[1]); res.append(np.sqrt(np.mean((w - A @ coef) ** 2)))
W, c, r = float(np.median(Ws)), float(np.median(cs)), float(np.median(res))
out = dict(W_m=round(W, 4), c_px=round(c, 3), row_noise_px=round(r, 3), W_sd_over_frames=round(float(np.std(Ws)), 4),
           n_frames=len(Ws), method=__doc__.strip())
json.dump(out, open(os.path.join(PKG, 'solution', 'band_width.json'), 'w'), indent=1); print(out)
