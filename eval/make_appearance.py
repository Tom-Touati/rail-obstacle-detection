"""v24 S3 artefact solution_v24/appearance_llr.json: Gaussian silhouette model person vs non-person blob, EXTERNAL data only
(RailGoerl24 clean scenarios, native stride-30 frames, Mask2Former segmentation as the ride; the ride is not read).
Features of a blob >= 24 px high: ln(w/h), fill = area / (w h), ln(height in m = h * Z_foot / F_PX).
Person: component with person_frac >= 0.5 overlapping an annotated person box (IoU > 0.3), on the followed band corridor.
Non-person: any corridor component with person_frac < 0.5 away from every annotated box. Pole / vehicle / other counted per
dominant label for the report.
    python eval/make_appearance.py [--rg <railgoerl24 dir>]
"""
import argparse, json, math, os, sys
import numpy as np
from PIL import Image
PKG = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, os.path.join(PKG, 'solution_v24'))
import params as P  # noqa: E402
from camera import FrameView  # noqa: E402
BASE = {k: getattr(P, k) for k in ('F_PX', 'F_TIMES_H', 'F_FOOT', 'CAM_H', 'V_H', 'U_VP')}


def iou(a, b):
    x0, y0, x1, y1 = max(a[0], b[0]), max(a[1], b[1]), min(a[2], b[2]), min(a[3], b[3])
    i = max(0, x1 - x0) * max(0, y1 - y0)
    return i / max(1e-9, (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - i)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--rg', default=os.path.join(PKG, 'eval', 'external', 'railgoerl24'))
    ap.add_argument('--out', default=os.path.join(PKG, 'solution_v24', 'appearance_llr.json'))
    a = ap.parse_args()
    geo = json.load(open(os.path.join(PKG, 'eval', 'out', 'cue_refit_geometry.json'), encoding='utf-8'))
    f = geo['f_px']; sc = {s: g for s, g in geo['scenarios'].items() if g['clean']}
    truth = [t for t in json.load(open(os.path.join(a.rg, 'truth.json'), encoding='utf-8')) if t['scenario'] in sc]
    F = {'person': [], 'other': []}
    for t in truth:
        lp, rp = [os.path.join(a.rg, 'seg', d, t['stem'] + '.png') for d in ('labels', 'rail')]
        if not (os.path.isfile(lp) and os.path.isfile(rp)):
            continue
        g = sc[t['scenario']]
        for k, v in dict(F_PX=f, F_TIMES_H=f * g['h'], F_FOOT=f * (g['h'] + 0.09), CAM_H=g['h'], V_H=g['v_h'], U_VP=g['u_vp']).items():
            setattr(P, k, v)
        view = FrameView(np.array(Image.open(lp)), np.array(Image.open(rp)))
        boxes = [b['box'] for b in t['boxes'] if b['cls'] == 'person']
        allb = [b['box'] for b in t['boxes']]
        for c in view._components():
            if c['h'] < 24:
                continue
            box = [c['x'], c['top'], c['x'] + c['w'], c['top'] + c['h']]
            feat = [math.log(max(c['w'], 1.0) / c['h']), min(1.0, c['area'] / max(1.0, c['w'] * c['h'])), math.log(max(c['h'] * c['Z'] / P.F_PX, 0.2))]
            if c['person_frac'] >= 0.5 and any(iou(box, b) > 0.3 for b in boxes):
                F['person'].append(feat)
            elif c['person_frac'] < 0.5 and not any(iou(box, b) > 0.05 for b in allb):
                F['other'].append(feat)
    for k, v in BASE.items():
        setattr(P, k, v)
    Fp, Fo = np.array(F['person']), np.array(F['other'])
    out = dict(source='RailGoerl24 clean scenarios, native stride-30 frames, Mask2Former Mapillary segmentation; external only',
               features=['ln(w/h)', 'fill area/(w h)', 'ln(height m)'], n_person=len(Fp), n_other=len(Fo), min_hp=24,
               mu_person=Fp.mean(0).tolist(), sd_person=np.maximum(Fp.std(0), 0.05).tolist(),
               mu_other=Fo.mean(0).tolist(), sd_other=np.maximum(Fo.std(0), 0.05).tolist())
    json.dump(out, open(a.out, 'w', encoding='utf-8'), indent=1)
    # in-sample separation report (AUC of the llr on the same external samples; the ride is not used)
    def llr(x):
        lp = -0.5 * (((x - np.array(out['mu_person'])) / np.array(out['sd_person'])) ** 2).sum(1) - np.log(out['sd_person']).sum()
        ln = -0.5 * (((x - np.array(out['mu_other'])) / np.array(out['sd_other'])) ** 2).sum(1) - np.log(out['sd_other']).sum()
        return lp - ln
    sp, so = llr(Fp), llr(Fo)
    auc = float((sp[:, None] > so[None, :]).mean() + 0.5 * (sp[:, None] == so[None, :]).mean()) if len(sp) and len(so) else None
    print(json.dumps({k: out[k] for k in ('n_person', 'n_other', 'mu_person', 'mu_other')}), 'AUC in-sample', auc)
    print('mean llr person', sp.mean(), 'other', so.mean())


if __name__ == '__main__':
    main()
