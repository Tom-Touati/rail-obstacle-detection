"""Run pretrained rail detectors on package frames (exp/rail-models, 13 Dec 2026). Never reads evaluate.py.
python run_models.py OUT PKG_JSON... [--every N] [--models m2f,bise,railnet,tep]
Models (weights downloaded from the authors' own release links, see README.md):
  m2f     : Mask2Former (Swin) fine-tuned on RailSem19 (HF BhavanaMalla/Mask2Former_Finetuning_cityscapes_swin_railSem19_50epchs_1ptch_1024);
            class 3 'rail_raised_rail_embedded' = rail heads. Writes OUT/m2f/<pkg>/<stem>.png = P(rail) * 255, full resolution.
  bise    : BiSeNetV2 of xmba15/rail_marking, classes rail-raised / rail-track / background. OUT/bise/<pkg>/<stem>.png = P(rail-raised) * 255.
  railnet : Rail-Net (Sampson-Lee/Rail-Detection, Rail-DB), row-anchor rail lines: 4 rails x 52 rows (v = 200..710 step 10 for a 1280x720 picture).
  tep     : TEP-Net (irtrailenium/train-ego-path-detection), ego-path left/right rail polylines (regression, EfficientNet-B3, auto crop).
Lines go to OUT/lines_<pkg>.jsonl: {stem, k, railnet: [[x per anchor row or -1] x 4], railnet_p: [[P(exists)] x 4], tep: [[[x, y]...], [[x, y]...]]}."""
import json, os, sys, time
import cv2
import numpy as np
import torch
import torch.nn.functional as F

DL = os.path.expanduser(os.environ.get('P2_DL', '~/night_p2/dl'))
DEV = 'cuda' if torch.cuda.is_available() else 'cpu'
ANCH = np.arange(200, 711, 10)


def load_m2f():
    from transformers import Mask2FormerForUniversalSegmentation
    m = Mask2FormerForUniversalSegmentation.from_pretrained(os.path.join(DL, 'm2f')).to(DEV).eval().half()
    mean = torch.tensor([0.485, 0.456, 0.406], device=DEV).view(1, 3, 1, 1); std = torch.tensor([0.229, 0.224, 0.225], device=DEV).view(1, 3, 1, 1)

    @torch.no_grad()
    def run(bgr):
        H, W = bgr.shape[:2]; x = torch.from_numpy(bgr[:, :, ::-1].copy()).to(DEV).permute(2, 0, 1)[None].float() / 255.
        x = (x - mean) / std; ph = (32 - H % 32) % 32; pw = (32 - W % 32) % 32; x = F.pad(x, (0, pw, 0, ph))
        o = m(pixel_values=x.half())
        cl = o.class_queries_logits.float().softmax(-1)[..., :-1]; mk = o.masks_queries_logits.float().sigmoid()
        seg = torch.einsum('bqc,bqhw->bchw', cl, mk)
        seg = F.interpolate(seg, size=x.shape[-2:], mode='bilinear', align_corners=False)[0, :, :H, :W]
        seg = seg / seg.sum(0, keepdim=True).clamp_min(1e-6)
        return seg[3].cpu().numpy(), seg.argmax(0).byte().cpu().numpy()
    return run


def load_bise():
    sys.path.insert(0, os.path.join(DL, 'railmark', 'code'))
    from rail_marking.segmentation.models import BiSeNetV2
    m = BiSeNetV2(n_classes=3); m.load_state_dict(torch.load(os.path.join(DL, 'railmark', 'bisenetv2_checkpoint_BiSeNetV2_epoch_300.pth'), map_location='cpu')['state_dict'])
    m = m.to(DEV).eval()

    @torch.no_grad()
    def run(bgr):
        H, W = bgr.shape[:2]; x = cv2.resize(bgr, (1024, 512)) / 255.0
        x = torch.tensor(x.transpose(2, 0, 1)[None]).float().to(DEV); o = m(x)[0]
        p = o.softmax(0)[0][None, None]; p = F.interpolate(p, size=(H, W), mode='bilinear', align_corners=False)[0, 0]
        return p.cpu().numpy()
    return run


def load_railnet():
    def head(s):                                                                   # the repo has unresolved merge markers: keep HEAD of every block; drop the debug import
        out, st = [], 0
        for l in s.split('\n'):
            if l.startswith('<<<<<<<'): st = 1; continue
            if l.startswith('=======') and st == 1: st = 2; continue
            if l.startswith('>>>>>>>') and st == 2: st = 0; continue
            if st != 2 and 'IPython' not in l: out.append(l)
        return '\n'.join(out)
    tmp = os.path.join(DL, 'railnet', 'resolved', 'model'); os.makedirs(tmp, exist_ok=True)
    for fn in ('__init__.py', 'backbone.py', 'model.py', 'hubconf.py'):
        open(os.path.join(tmp, fn), 'w', encoding='utf-8').write(head(open(os.path.join(DL, 'railnet', 'code', 'model', fn), encoding='utf-8').read()))
    sys.path.insert(0, os.path.dirname(tmp))
    from model.model import parsingNet
    net = parsingNet(pretrained=False, backbone='18', cls_dim=(201, 52, 4))
    sd = torch.load(os.path.join(DL, 'railnet', 'best_model.pth'), map_location='cpu'); sd = {k[7:] if k.startswith('module.') else k: v for k, v in sd.items()}
    miss = net.load_state_dict(sd, strict=False); print('railnet missing/unexpected', len(miss.missing_keys), len(miss.unexpected_keys), flush=True)
    net = net.to(DEV).eval()
    mean = np.array([0.485, 0.456, 0.406]); std = np.array([0.229, 0.224, 0.225])

    @torch.no_grad()
    def run(bgr):
        H, W = bgr.shape[:2]; x = cv2.resize(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB), (800, 288)) / 255.0; x = (x - mean) / std
        o = net(torch.tensor(x.transpose(2, 0, 1)[None]).float().to(DEV))[0].float().cpu().numpy()       # (201, 52, 4)
        pr = np.exp(o - o.max(0)); pr /= pr.sum(0); pe = 1 - pr[-1]                                        # P(rail present at the anchor)
        q = pr[:-1] / pr[:-1].sum(0, keepdims=True); loc = (q * np.arange(200)[:, None, None]).sum(0)
        xs = loc * (W - 1) / 199.0; xs[o.argmax(0) == 200] = -1
        return xs.T.round(1).tolist(), pe.T.round(3).tolist()
    return run


def load_tep():
    sys.path.insert(0, os.path.join(DL, 'tep', 'code'))
    from src.utils.interface import Detector
    from PIL import Image
    st = {}

    def run(bgr, new_seq):
        if new_seq or 'd' not in st: st['d'] = Detector(os.path.join(DL, 'tep', 'code', 'weights', 'chromatic-laughter-5'), 'auto', 'pytorch', DEV)
        return st['d'].detect(Image.fromarray(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)))
    return run


def main():
    a = sys.argv[1:]; od = a[0]; every = 1; models = 'm2f,bise,railnet,tep'; pk = []
    i = 1
    while i < len(a):
        if a[i] == '--every': every = int(a[i + 1]); i += 2
        elif a[i] == '--models': models = a[i + 1]; i += 2
        else: pk.append(a[i]); i += 1
    models = models.split(','); R = {}
    for mn in models: R[mn] = globals()['load_' + mn]()
    for pkp in pk:
        P = json.load(open(pkp, encoding='utf-8')); name = P.get('name') or os.path.basename(pkp)[:-5]
        for mn in ('m2f', 'bise'):
            if mn in R: os.makedirs(os.path.join(od, mn, name), exist_ok=True)
        out = open(os.path.join(od, 'lines_%s.jsonl' % name), 'w', encoding='utf-8'); T = {m: [] for m in models}; first = True
        for k, f in enumerate(P['frames']):
            if k % every: continue
            img = f['img']
            for alt in (os.path.join(os.path.expanduser('~/harness_dino/data/simx'), name, os.path.basename(img)),
                        os.path.join(os.path.expanduser('~/night_p2/frames'), os.path.basename(img))):
                if not os.path.exists(img): img = alt
            bgr = cv2.imread(img)
            if bgr is None: continue
            stem = f.get('stem') or os.path.splitext(os.path.basename(img))[0]; rec = dict(stem=stem, k=k)
            for mn, fn in R.items():
                t0 = time.perf_counter()
                if mn == 'm2f':
                    p, lab = fn(bgr); cv2.imwrite(os.path.join(od, 'm2f', name, stem + '.png'), (p * 255).astype(np.uint8))
                elif mn == 'bise':
                    p = fn(bgr); cv2.imwrite(os.path.join(od, 'bise', name, stem + '.png'), (p * 255).astype(np.uint8))
                elif mn == 'railnet':
                    rec['railnet'], rec['railnet_p'] = fn(bgr)
                elif mn == 'tep':
                    rec['tep'] = fn(bgr, first)
                if DEV == 'cuda': torch.cuda.synchronize()
                T[mn].append(1e3 * (time.perf_counter() - t0))
            first = False; out.write(json.dumps(rec) + '\n')
        out.close(); print(name, len(T[models[0]]), {m: round(float(np.median(v)), 1) for m, v in T.items() if v}, flush=True)


if __name__ == '__main__':
    main()
