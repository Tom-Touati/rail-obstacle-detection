"""Prototype (NOT in any submitted solution): follow the ego track by its two rail heads instead of the centre of the
'Rail Track' mask run. Motivation (OSDaR23 held-out test, DECISIONS #43): where several tracks run side by side the
segmenter labels them and the ballast between as ONE run, so the run centre lies between tracks.

Per row v (bottom up), the rail-head spacing is known from the calibration: s(v) = gauge * (v - v_h) / h px. A ridge
filter on the grey image marks thin bright lines; the centre c maximising ridge(c - s/2) + ridge(c + s/2), searched
near the prediction from the rows below, is the track centre. Start: the ego track's bottom-row centre is fixed by the
mounting (the train stands on it), searched within +-120 px of the rail vanishing point column.
Dev sequences: 9_station_ruebenkamp_9.1, 15_construction_vehicle_15.1. Everything else is held out.
"""
import numpy as np
import cv2

GAUGE_HEAD = 1.435 + 0.07          # m between rail-head centres (gauge + head width)


def predicted_centre(v, v_h, u_vp, f_px, F, k):
    """Ego-track centre column at row v for a constant-curvature track (k 1/m, + = right): lateral k Z^2 / 2."""
    Z = F / max(v - v_h, 0.5)
    return u_vp + f_px * k * Z / 2.0


def follow(gray, rail_mask, v_h, u_vp, cam_h, v_top=None, k=None, f_px=None, F=None, start_m=0.8, corridor_m=1.2):
    H, W = gray.shape
    g = cv2.GaussianBlur(gray.astype(np.float32), (3, 3), 0)
    centre = np.full(H, np.nan)
    c_prev, dc, miss = None, 0.0, 0
    v_stop = int(v_h) + 4 if v_top is None else v_top
    for v in range(H - 1, v_stop, -1):
        s = GAUGE_HEAD * (v - v_h) / cam_h                 # px between the two rail heads
        if s < 4:
            break
        kw = max(1, int(round(0.04 * s)))                  # ridge half-width ~ head width
        row = g[v]
        ridge = row - 0.5 * (np.roll(row, kw) + np.roll(row, -kw))
        ridge[:kw] = ridge[-kw:] = 0
        ridge = np.maximum(ridge, 0)
        Z = F / (v - v_h) if F else None
        u_k = predicted_centre(v, v_h, u_vp, f_px, F, k) if k is not None else u_vp
        if c_prev is None:
            half0 = start_m * f_px / Z if k is not None else 120
            lo, hi = int(u_k - half0), int(u_k + half0)
        else:
            pred = c_prev + dc
            tol = max(3.0, 0.15 * s) + 2 * miss
            lo, hi = int(pred - tol), int(pred + tol) + 1
            if k is not None:                                    # stay within a corridor around the INS prediction
                band = (corridor_m + 0.3 * abs(k) * Z * Z / 2.0) * f_px / Z
                lo, hi = max(lo, int(u_k - band)), min(hi, int(u_k + band) + 1)
        cs = np.arange(max(int(s / 2) + 1, lo), min(W - int(s / 2) - 1, hi))
        if len(cs) == 0:
            break
        half = s / 2
        sc = np.interp(cs - half, np.arange(W), ridge) + np.interp(cs + half, np.arange(W), ridge)
        ok = rail_mask[v, cs] if rail_mask is not None else np.ones(len(cs), bool)
        sc = np.where(ok, sc, 0)
        j = int(np.argmax(sc))
        strong = sc[j] > 4.0 * max(1.0, np.median(np.abs(ridge[max(0, lo):min(W, hi)])) + 1)
        if strong:
            c = float(cs[j])
            if c_prev is not None:
                dc = 0.8 * dc + 0.2 * (c - c_prev)
            centre[v] = c; c_prev = c; miss = 0
        else:
            miss += 1
            if c_prev is not None:
                c_prev = c_prev + dc
            if miss > 30:
                break
    return centre
