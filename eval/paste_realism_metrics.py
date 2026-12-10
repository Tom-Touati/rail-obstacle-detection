"""Metrics of the paste-realism study (pre-registered: eval/out/paste_realism_prereg.md, section 4).

features(img, box)  -> 14 hand features of a person crop (box enlarged by 25 %) of a BGR image
pixel_vec(img, box) -> 32x16 grey high-pass crop (flattened)
auc_features / auc_pixels: real = 1 vs paste = 0 classifiers, trained on one set of instances, AUC on another
f1_f2(labels, box): the person-label rate (F1) and blob (F2) outcomes of one instance from a segmentation label image
"""
import numpy as np
import cv2
try:
    from sklearn.experimental import enable_hist_gradient_boosting  # noqa: F401 (sklearn < 1.0)
except ImportError:
    pass
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import GroupKFold
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline

PERSON_IDS = (19, 20, 21, 22)
FEATURE_NAMES = ['lap_in', 'lap_ring', 'lap_ratio', 'grad_in', 'grad_ring', 'grad_ratio', 'noise_in', 'noise_ring',
                 'lum_diff', 'lum_std_ratio', 'sat_diff', 'border_grad', 'blockiness', 'edge_width']


def _crop(img, box, grow):
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    gx, gy = max(6, int(grow * w)), max(6, int(grow * h))
    X0, Y0, X1, Y1 = max(0, int(x0) - gx - 8), max(0, int(y0) - gy - 8), min(img.shape[1], int(x1) + gx + 8), min(img.shape[0], int(y1) + gy + 8)
    return img[Y0:Y1, X0:X1], (x0 - X0, y0 - Y0, x1 - X0, y1 - Y0), (gx, gy)


def features(img, box):
    c, (x0, y0, x1, y1), (gx, gy) = _crop(img, box, 0.4)
    x0, y0, x1, y1 = [int(round(v)) for v in (x0, y0, x1, y1)]
    Y = cv2.cvtColor(c, cv2.COLOR_BGR2GRAY).astype(np.float32)
    S = cv2.cvtColor(c, cv2.COLOR_BGR2HSV)[:, :, 1].astype(np.float32)
    H, W = Y.shape
    inner = np.zeros((H, W), bool); inner[max(0, y0):y1, max(0, x0):x1] = True
    outer = np.zeros((H, W), bool); outer[max(0, y0 - gy):y1 + gy, max(0, x0 - gx):x1 + gx] = True
    ring = outer & ~inner
    band = np.zeros((H, W), bool); band[max(0, y0 - 2):y1 + 2, max(0, x0 - 2):x1 + 2] = True
    band[y0 + 2:y1 - 2, x0 + 2:x1 - 2] = False
    lap = cv2.Laplacian(Y, cv2.CV_32F)
    gx_ = cv2.Sobel(Y, cv2.CV_32F, 1, 0); gy_ = cv2.Sobel(Y, cv2.CV_32F, 0, 1)
    g = np.hypot(gx_, gy_)
    f = {}
    f['lap_in'] = float(np.log1p(lap[inner].var())); f['lap_ring'] = float(np.log1p(lap[ring].var()))
    f['lap_ratio'] = f['lap_in'] - f['lap_ring']
    f['grad_in'] = float(g[inner].mean()); f['grad_ring'] = float(g[ring].mean())
    f['grad_ratio'] = float(np.log((g[inner].mean() + 1) / (g[ring].mean() + 1)))
    mad = lambda a: float(1.4826 * np.median(np.abs(a - np.median(a))))
    f['noise_in'] = mad(lap[inner]); f['noise_ring'] = mad(lap[ring])
    f['lum_diff'] = float(Y[inner].mean() - Y[ring].mean())
    f['lum_std_ratio'] = float(np.log((Y[inner].std() + 1) / (Y[ring].std() + 1)))
    f['sat_diff'] = float(S[inner].mean() - S[ring].mean())
    f['border_grad'] = float(g[band].mean() / (g[ring].mean() + 1))
    dx = np.abs(np.diff(Y, axis=1))
    cols = np.arange(dx.shape[1])
    sel = inner[:, :-1]
    on8 = (cols % 8 == 7)[None, :] & sel
    off8 = (cols % 8 != 7)[None, :] & sel
    f['blockiness'] = float(dx[on8].mean() - dx[off8].mean()) if on8.any() and off8.any() else 0.0
    # edge width: luminance profile across the box, rows 20-80 % of the height
    r0, r1 = y0 + int(0.2 * (y1 - y0)), y0 + int(0.8 * (y1 - y0))
    prof = Y[max(0, r0):max(r0 + 1, r1), max(0, x0 - 6):x1 + 6].mean(0)
    if len(prof) > 8:
        d = np.abs(np.diff(cv2.GaussianBlur(prof.reshape(1, -1), (0, 0), 0.7).ravel()))
        k = int(np.argmax(d)); lo, hi = max(0, k - 3), min(len(prof), k + 5)
        f['edge_width'] = float((prof[lo:hi].max() - prof[lo:hi].min()) / (d[k] + 1e-3))
    else:
        f['edge_width'] = 0.0
    return np.array([f[n] for n in FEATURE_NAMES], np.float64)


def pixel_vec(img, box):
    c, (x0, y0, x1, y1), (gx, gy) = _crop(img, box, 0.25)
    Y = cv2.cvtColor(c, cv2.COLOR_BGR2GRAY).astype(np.float32)
    hp = Y - cv2.GaussianBlur(Y, (0, 0), 2.0)
    sub = hp[max(0, int(y0 - 0.25 * (y1 - y0))):int(y1 + 0.25 * (y1 - y0)), max(0, int(x0 - 0.25 * (x1 - x0))):int(x1 + 0.25 * (x1 - x0))]
    if sub.size < 16:
        sub = hp
    return cv2.resize(sub, (16, 32), interpolation=cv2.INTER_AREA).ravel().astype(np.float64)


def _fit_gb():
    return HistGradientBoostingClassifier(random_state=0)


def _fit_lr():
    return make_pipeline(StandardScaler(), LogisticRegression(C=0.05, max_iter=2000))


def auc_train_test(Xtr, ytr, Xte, yte, kind):
    m = _fit_gb() if kind == 'gb' else _fit_lr()
    m.fit(Xtr, ytr)
    return float(roc_auc_score(yte, m.predict_proba(Xte)[:, 1]))


def auc_grouped_cv(X, y, groups, kind, k=5):
    """Grouped k-fold AUC (pooled out-of-fold scores); NaN if a fold has one class."""
    X, y, groups = np.asarray(X), np.asarray(y), np.asarray(groups)
    sc = np.full(len(y), np.nan)
    for tr, te in GroupKFold(min(k, len(set(groups)))).split(X, y, groups):
        if len(set(y[tr])) < 2:
            continue
        m = _fit_gb() if kind == 'gb' else _fit_lr()
        m.fit(X[tr], y[tr]); sc[te] = m.predict_proba(X[te])[:, 1]
    ok = ~np.isnan(sc)
    return float(roc_auc_score(y[ok], sc[ok]))


def f1_f2(labels, box):
    """F1: person-labelled pixels on >= 50 % of the box rows. F2: a person-label component (8-connected, height >= 3 px)
    with box IoU >= 0.3. Returns (bool, bool)."""
    x0, y0, x1, y1 = [int(round(v)) for v in box]
    x0, y0, x1, y1 = max(0, x0), max(0, y0), min(labels.shape[1], x1), min(labels.shape[0], y1)
    pm = np.isin(labels, PERSON_IDS).astype(np.uint8)
    sub = pm[y0:y1, x0:x1]
    f1 = bool(sub.size and (sub.any(1)).mean() >= 0.5)
    n, cc, st, _ = cv2.connectedComponentsWithStats(pm, 8)
    f2 = False
    for k in range(1, n):
        x, y, w, h, _a = st[k]
        if h < 3:
            continue
        ix = max(0, min(x + w, x1) - max(x, x0)); iy = max(0, min(y + h, y1) - max(y, y0))
        inter = ix * iy
        iou = inter / float(w * h + (x1 - x0) * (y1 - y0) - inter)
        if iou >= 0.3:
            f2 = True; break
    return f1, f2


def wilson(k, n, z=1.96):
    if n == 0:
        return (float('nan'), float('nan'))
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    r = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (round(c - r, 3), round(c + r, 3))
