"""rails39's causal switch-span pass (runs/night2/r_rails/rails39.py, unchanged) fed with a pretrained model's rail map instead of the grey picture.
python run_model39.py MODEL_OUT_DIR MODEL(m2f|bise) OUT_DIR PACKAGE...   -> OUT_DIR/h_<package>.json in score39.py's format.
Env as rails39: HARNESS_DATA (packages/<pkg>.json), SPAN_LOGS (span_d0_<pkg>.jsonl). P2_BLUR (px, default 0) blurs the map first."""
import json, os, sys, time
import cv2
import numpy as np
import rails39 as R

BLUR = float(os.environ.get('P2_BLUR', '0'))
if 'P2_HALF' in os.environ:                       # wider bird's-eye strip (rails39 uses 4.5 m each side): the joining track's far rail is 4.2 m out where the tracks are clear
    R.HALF = float(os.environ['P2_HALF']); R.NX = int(2 * R.HALF / R.DX); R.XS = (np.arange(R.NX) + 0.5) * R.DX - R.HALF


CENTRE = os.environ.get('P2_CENTRE', 'span')    # span: the span log's band centre (Mapillary track bed); tep: the middle of TEP-Net's two ego rails


def tep_prof(rec, vh, g, H=720):
    """profile rows [z, w, -1, -1, -1, -1, c] far to near from TEP-Net's ego rails: c(v) = quadratic fit of the rails' middle, extended to R.ZMAX"""
    t = rec.get('tep') or []
    if len(t) != 2 or len(t[0]) < 5 or len(t[1]) < 5: return None
    a = {int(y): x for x, y in t[0]}; b = {int(y): x for x, y in t[1]}; ys = sorted(set(a) & set(b))
    ys = [y for y in ys if y > vh + 8]
    if len(ys) < 5: return None
    v = np.array(ys, float); c = np.array([0.5 * (a[y] + b[y]) for y in ys]); w = np.array([b[y] - a[y] for y in ys])
    p = np.polyfit(v, c, 2 if len(v) >= 10 else 1); v0 = max(vh + g['F_TIMES_H'] / R.ZMAX, vh + 3)
    vv = np.arange(np.ceil(v0), H - 1, 2.0); z = g['F_TIMES_H'] / (vv - vh)
    return [[float(zz), 1.435, -1, -1, -1, -1, float(np.polyval(p, x))] for zz, x in zip(z, vv)]


def run(mo, model, pkn, od):
    pk, g, L = R.packs(pkn); S = R.RailSpans(g); H = []; T = []
    TL = {}
    if CENTRE == 'tep':
        for l in open(os.path.join(mo, 'lines_%s.jsonl' % pkn), encoding='utf-8'): r = json.loads(l); TL[r['k']] = r
    for e in L:
        f = pk['frames'][e['k']]; stem = f.get('stem') or os.path.splitext(os.path.basename(f['img']))[0]
        im = cv2.imread(os.path.join(mo, model, pkn, stem + '.png'), cv2.IMREAD_GRAYSCALE)
        if im is None: continue
        t0 = time.perf_counter(); im = im.astype(np.float32)
        if BLUR > 0: im = cv2.GaussianBlur(im, (0, 0), BLUR)
        prof = e['prof']
        if CENTRE == 'tep':
            prof = tep_prof(TL.get(e['k'], {}), e['vh'], g, im.shape[0])
            if prof is None: continue
        S.update(im, e['vh'], prof, e['odo']); sp = S.spans(); T.append(1e3 * (time.perf_counter() - t0)); H.append(dict(k=e['k'], odo=e['odo'], spans=sp))
    json.dump(dict(H=H, looks=S.looks, ms=float(np.median(T)), ms_p95=float(np.percentile(T, 95)), line_m=L[-1]['odo'] - L[0]['odo']), open(os.path.join(od, 'h_%s.json' % pkn), 'w', encoding='utf-8'))
    print(pkn, len(H), 'final', [(s['s0'], s['s1'], s['points'], s['looks'], s['near']) for s in S.spans()], flush=True)


if __name__ == '__main__':
    mo, model, od = sys.argv[1:4]; os.makedirs(od, exist_ok=True)
    for p in sys.argv[4:]: run(mo, model, p, od)
