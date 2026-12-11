"""Step 3 side test: naming a crop at a known distance, CLIP (zero-shot) against one open-vocabulary detector (OWLv2), real pictures only.
Crops = the truth box with 40 % padding: RailGoerl24 persons of the walks and standing clips, its by-eye object boxes; OSDaR23 persons, poles
(catenary and signal poles) and bicycles with their lidar distance. DEV / HELD as in real.json (OSDaR23 = HELD: never used to set anything).
    python bench_naming.py OUT.json        (GPU if present) -> accuracy per distance band and milliseconds per crop"""
import collections, glob, sys, time

import cv2
import numpy as np

from common import *
from variants import naming as N

H = os.path.expanduser; RGT, OSD, RG = H(os.environ.get('RGTRUTH', '~/v23/main/eval/external/railgoerl24/truth.json')), H(os.environ.get('OSDAR', '~/harness/osdar23')), H(os.environ.get('RG', '~/harness/rg'))
OWL = 'google/owlv2-base-patch16-ensemble'
REAL = load(os.path.join(HERE, 'real.json')); SPLIT = {}
for q in REAL['sequences'] + REAL['static']:
    SPLIT[q['package'][2:4] if q['package'][:3] != 'rgs' else q['package'][3:5]] = q['split']
KIND = {'box on rail': 'box', 'person lying along': 'person', 'branch': 'branch', 'wheelchair': 'wheelchair', 'ladder': 'ladder', 'bicycle': 'bicycle', 'gate': 'gate'}


def samples():
    out = []; G = load(os.path.join(REPO, 'eval/out/cue_refit_geometry.json')); f = G['f_px']; T = {e['stem']: e for e in load(RGT)}
    for e in T.values():
        rec = e['stem'][:2]; sp = SPLIT.get(rec)
        if sp is None: continue
        g = G['scenarios'][e['scenario']]
        for b in e['boxes']:
            x0, y0, x1, y1 = b['box']
            if b['cls'] == 'person' and y1 < 716 and y1 - y0 >= 10 and abs((x0 + x1) / 2 - g['u_vp']) < max(4, y1 - g['v_h']) / g['h']:
                out.append(dict(src='rg', rec=rec, split=sp, img=f'{RG}/{e["stem"]}.jpg', box=b['box'], cls='person', eq=4655 * 1.75 / (y1 - y0)))
    for o in load(os.path.join(REPO, 'eval/labels/v26_rg_objects.json'))['objects']:
        rec = f"{o['rec']:02d}"; c = KIND.get(o['kind'])
        if c is None or o['boxes'] == 'truth': continue
        for fr in (o['f'] if isinstance(o['f'], list) else [o['f']]):
            x0, y0, x1, y1 = o['boxes'][0]; out.append(dict(src='rg', rec=rec, split=SPLIT.get(rec, 'DEV'), img=f'{RG}/{rec}_{fr:08d}.jpg', box=o['boxes'][0], cls=c, eq=None))
    for d in sorted(glob.glob(f'{OSD}/*/truth.json')):
        t = load(d)
        for fr in t['frames']:
            for o in fr['objects']:
                c = {'person': 'person', 'catenary_pole': 'pole', 'signal_pole': 'pole', 'bicycle': 'bicycle'}.get(o['type'])
                if c and o.get('in_crop', True) and o['bbox'][3] - o['bbox'][1] >= 10 and 0 <= o['bbox'][0] and o['bbox'][2] <= 1280 and o['bbox'][3] <= 720:
                    out.append(dict(src='osdar', rec=t['sequence'], split='HELD', img=f"{os.path.dirname(d)}/frames/{fr['frame']}", box=o['bbox'], cls=c, eq=o['X']))
    return [s for s in out if os.path.exists(s['img'])]


def crop(img, box, pad=0.4):
    x0, y0, x1, y1 = box; s = max(x1 - x0, y1 - y0) * (1 + 2 * pad); s = max(s, 24); cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    M = np.float32([[224 / s, 0, -(cx - s / 2) * 224 / s], [0, 224 / s, -(cy - s / 2) * 224 / s]]); return cv2.warpAffine(img, M, (224, 224), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)


class Owl:
    def __init__(self):
        import torch
        from transformers import Owlv2ForObjectDetection, Owlv2Processor
        self.t = torch; self.dev = 'cuda' if torch.cuda.is_available() else 'cpu'; self.p = Owlv2Processor.from_pretrained(OWL); self.m = Owlv2ForObjectDetection.from_pretrained(OWL).to(self.dev).eval()
        self.q = [f'a photo of a {N.CLASSES[c]}' for c in N.CLASSES]

    def __call__(self, crop):
        with self.t.no_grad():
            x = self.p(text=[self.q], images=np.ascontiguousarray(crop[:, :, ::-1]), return_tensors='pt').to(self.dev); o = self.m(**x)
            lg = o.logits[0].sigmoid().max(0).values.cpu().numpy()                 # best box per query
        return list(N.CLASSES)[int(np.argmax(lg))], float(lg.max())


if __name__ == '__main__':
    S = samples(); print(len(S), 'crops', collections.Counter((s['src'], s['cls']) for s in S)); C = N.Namer(res=1.0); O = Owl(); R = []
    for s in S:
        im = cv2.imread(s['img']); im = cv2.resize(im, (1280, 720)) if im.shape[1] != 1280 else im; c = crop(im, s['box'])
        t = time.perf_counter(); e = C.encode([c])[0]; p = np.exp(100 * C.T @ e); p /= p.sum(); k = int(np.argmax(p)); tc = 1e3 * (time.perf_counter() - t)
        t = time.perf_counter(); oc, os_ = O(c); to = 1e3 * (time.perf_counter() - t)
        R.append(dict(s, clip=C.names[k], clip_p=float(p[k]), clip_ms=tc, owl=oc, owl_s=os_, owl_ms=to, px=s['box'][3] - s['box'][1]))
    save(sys.argv[1], R)
    for sp in ('DEV', 'HELD'):
        for lo, hi in ((10, 20), (20, 40), (40, 80), (80, 2000)):
            x = [r for r in R if r['split'] == sp and lo <= r['px'] < hi]
            if x: print(f"{sp} {lo:3d}-{hi:4d} px: n {len(x):4d}  CLIP right {np.mean([r['clip'] == r['cls'] for r in x]):.2f}  OWLv2 right {np.mean([r['owl'] == r['cls'] for r in x]):.2f}", dict(collections.Counter(r['cls'] for r in x)))
    print('ms per crop: CLIP', round(float(np.median([r['clip_ms'] for r in R])), 1), 'OWLv2', round(float(np.median([r['owl_ms'] for r in R])), 1))
