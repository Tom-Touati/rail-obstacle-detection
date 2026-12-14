"""fardet (14 Dec): four (+1) camera methods for 'is there an object on the rail at this range?' on ONE common crop per sample, by range band.
Nothing is tuned on these crops: every method's score, prompt list, region and class set is fixed below before any score was seen.

Samples (HARNESS_DATA packages, labels as m_auc_dump.ext_rows reads them): per picture, a crop at
  pos   a labelled thing's range (upright / lying person -> 'human'; box, bicycle, wheelchair, ladder, branch, gate, tripod -> 'nonhuman');
        'at switch' if the picture's by-eye zone is 'switch' or a switch echo is within 30 m (as o_multi)
  neg   'empty switch' (switch echo, no thing within WIDE), 'ghost' (ghost echo, no thing within WIDE), 'empty' (a random range on the
        visible track, nothing within WIDE, no switch echo within 30 m)
Held-out only: LORO recordings (11 12 13 14 46 48 54 55 57a, A and B packages; the k-NN store of each is its LORO rebuild), HELD recordings
(02a 37 15 s34 43 47; not in any store), and the ride (test only; not in any store). rg05a / rg60 / rgs29 are in the store -> left out.
Common crop (the solution's far-crop geometry crop25.py: 96 source px, foot at (48, 70) of 96, x4 = 384 px; widened to 4 m at least
near the train): square of side W = max(96, 4 m x s) source px, s = F_PX / z px per metre, foot point (u, v) at (0.5 W, 0.73 W), v = V_H +
F_FOOT / z, u = rail centre at row v from the package's stored rail mask (followed up from the bottom row). Methods:
  dtxt   dino.txt ViT-L/14 (the solution's namer model) on the crop at 224: log-odds of the 'object' prompts against the 'empty' prompts
  knn    DINOv3 ViT-S/16 (the strip detector's backbone) on a 3 m square around the same foot (144 px = 1/3 m patches), mean unit embedding of
         patch rows 0.33 m below to 1.33 m above the foot x the middle 1 m, k-NN (k 10) 'a thing' share of the LORO store store18_v3.npz
  m2f    Mapillary Mask2Former on the 384 px crop: share of non-background ('thing', camera.py BACKGROUND complement) pixels in the box
         1.5 m above to 0.2 m below the foot, +-1 m across
  owl    OWLv2 base (open-vocabulary detector, on disk) on the 384 px crop: largest box score of the generic queries whose box centre is
         within +-1 m across and 0 to 2 m above the foot
  hole   rail continuity from the same Mapillary output: 1 - (rail-class share in the 1 m above the foot) / (rail-class share in the 0.5 m
         below), +-1 m across (our rail should be visible and is not)
    python fardet.py OUT_DIR [--cap 12] [--seed 0]
Never reads evaluate.py."""
import argparse, io, json, math, os, random, sys, time

import cv2
import numpy as np

DATA = os.environ.get('HARNESS_DATA', os.path.expanduser('~/harness_dino/data'))
ART = os.environ.get('FARDET_ART', os.path.expanduser('~/night_multi/art'))
LORO = {'rg11', 'rg12', 'rg13', 'rg14', 'rg46', 'rg48', 'rg54', 'rg55', 'rg57a'}
PKS = ['x_rg11_A', 'x_rg11_B', 'x_rg12_A', 'x_rg12_B', 'x_rg13_A', 'x_rg13_B', 'x_rg14_A', 'x_rg14_B', 'x_rg46_A', 'x_rg46_B', 'x_rg48_A', 'x_rg48_B',
       'x_rg57a_A', 'x_rg54_A', 'x_rg55_A', 'x_rg02a_B', 'x_rg02a_B~g', 'x_rg37_B', 'x_rg37_B~g', 'x_rg15_B', 'x_rgs34_B', 'x_rg43_A', 'x_rg47_A', 'ride']
BANDS = [(0, 150), (150, 300), (300, 500), (500, 700)]
TOL = lambda z: max(5.0, 0.03 * z); WIDE = lambda z: max(15.0, 0.10 * z)
POS_TXT = ['an object on the railway track', 'a person on the railway track', 'an obstacle on the rails']
NEG_TXT = ['an empty railway track', 'empty railway tracks and ballast', 'railway tracks with nothing on them']
OWL_Q = ['a person', 'an object', 'an obstacle', 'a bicycle', 'a box', 'an animal']
BACKGROUND = {2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 23, 24, 25, 26, 27, 28, 29, 30, 31, 36, 41, 43, 63, 64}
RAIL = 12
RIDE_G = dict(F_PX=4655.0, F_FOOT=10994.0, V_H=355.3, U_VP=670.3)          # tools/calib/calibration.json (F.h 10572 rail top; ballast plane 10994)


def rec(pn): return 'ride' if pn == 'ride' else pn[2:].split('_')[0]
def band(z): return next((i for i, (a, b) in enumerate(BANDS) if a <= z < b), None)


def rail_centre(rail, v, g):
    """rail centre column at row v: followed up from the bottom row inside +-1.2 m of the previous centre"""
    H, W = rail.shape; m = rail >= 128; c = None
    for r in range(H - 1, int(v) - 1, -1):
        s = g['F_PX'] / max(g['F_FOOT'] / max(r - g['V_H'], 1.0), 1.0); xs = np.nonzero(m[r])[0]
        if c is None:
            if len(xs) == 0: continue
            near = xs[np.abs(xs - g['U_VP']) < 0.4 * W]; c = float(np.median(near)) if len(near) else None; continue
        xs = xs[np.abs(xs - c) <= max(3.0, 1.2 * s)]
        if len(xs): c = 0.7 * c + 0.3 * float(xs.mean())
    return c


def samples(cap, seed):
    rng = random.Random(seed); out = []
    for pn in PKS:
        p = json.load(open(os.path.join(DATA, 'packages', pn + '.json'), encoding='utf-8')); g = p.get('geometry', RIDE_G); F = p['frames']
        z0 = g['F_FOOT'] / (717.0 - g['V_H'])
        objs = p['objects']; ech = p.get('echoes', []); sws = p.get('switches', []) if pn == 'ride' else []
        cand = {}
        for f in F:
            i = f['i']; sc = f.get('scale', 1.0); zmin = z0 if sc >= 0.9 else 1.15 * z0 / sc
            zt = lambda o: (o['z'].get(str(i)) if 'z' in o else o['s'] - f['odo'])
            oz = [(o, zt(o)) for o in objs if zt(o) is not None]; ez = [(e, e['z'].get(str(i))) for e in ech if e['z'].get(str(i)) is not None]
            ez += [({'kind': 'switch', 'name': f'ride_sw{k}'}, s - f['odo']) for k, s in enumerate(sws)]
            ppl = list(f.get('people', [])); swz = [z for e, z in ez if e['kind'] == 'switch']
            busy = [z for _, z in oz] + ppl
            for o, z in oz:
                if not (zmin <= z < 700): continue
                grp = 'human' if o['cls'] == 'person' else 'nonhuman'; atsw = f.get('zone') == 'switch' or any(abs(z - s) <= 30 for s in swz)
                cand.setdefault((grp, band(z)), []).append(dict(pk=pn, i=i, z=z, kind=grp, thing=rec(pn) + ':' + o['name'].split('_')[-1] + ('' if pn == 'ride' else ''), cls=o['cls'], lying=o.get('kind') == 'object' and o['cls'] == 'person', atsw=atsw))
            for e, z in ez:
                if not (zmin <= z < 700) or any(abs(z - b) <= WIDE(b) for b in busy): continue
                k = 'empty switch' if e['kind'] == 'switch' else 'ghost'
                cand.setdefault((k, band(z)), []).append(dict(pk=pn, i=i, z=z, kind=k, thing=rec(pn) + ':' + e['name'].split('_')[-1]))
            if pn.endswith('~g'): continue                                     # same pictures as the plain package: only its ghost echoes
            for _ in range(3):
                z = math.exp(rng.uniform(math.log(max(zmin, 30.0)), math.log(700.0)))
                if any(abs(z - b) <= WIDE(b) for b in busy + [z_ for _, z_ in ez]) or any(abs(z - s) <= 30 for s in swz): continue
                cand.setdefault(('empty', band(z)), []).append(dict(pk=pn, i=i, z=z, kind='empty', thing=rec(pn) + ':track')); break
        for (k, b), L in cand.items():
            if b is None: continue
            L = sorted(L, key=lambda d: d['i']); n = cap
            pick = L if len(L) <= n else [L[int(j * len(L) / n)] for j in range(n)]
            for d in pick: d['band'] = b; d['geo'] = g; d['img'] = F[d['i']]['img']; d['rail'] = F[d['i']]['rail']; out.append(d)
    return out


def cut(img, u, v, W, size, foot=(0.5, 0.73)):
    x0, y0 = u - foot[0] * W, v - foot[1] * W; k = size / W; M = np.array([[k, 0, -x0 * k], [0, k, -y0 * k]])
    return cv2.warpAffine(img, M, (size, size), flags=cv2.INTER_CUBIC if W < size else cv2.INTER_AREA, borderMode=cv2.BORDER_REPLICATE)


class DTxt:
    def __init__(self, dev):
        import torch; self.t = torch; self.dev = dev; repo = os.path.join(torch.hub.get_dir(), 'facebookresearch_dinov2_main'); sys.path.insert(0, repo)
        self.m = torch.hub.load(repo, 'dinov2_vitl14_reg4_dinotxt_tet1280d20h24l', source='local').to(dev).eval()
        from dinov2.hub.text.tokenizer import Tokenizer
        vp = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'bpe_simple_vocab_16e6.txt.gz')
        if not os.path.exists(vp): vp = os.path.expanduser('~/night_fardet/bpe_simple_vocab_16e6.txt.gz')
        tok = Tokenizer(vocab_path=io.BytesIO(open(vp, 'rb').read())).tokenize(POS_TXT + NEG_TXT).to(dev)
        with torch.no_grad(): T = self.m.encode_text(tok).float()
        self.T = torch.nn.functional.normalize(T, dim=-1); self.scale = float(self.m.logit_scale.exp()); self.m.text_model = None
        self.m = self.m.half(); self.mean = torch.tensor([0.485, 0.456, 0.406], device=dev).view(1, 3, 1, 1); self.std = torch.tensor([0.229, 0.224, 0.225], device=dev).view(1, 3, 1, 1)

    def __call__(self, crops):
        t = self.t; x = t.from_numpy(np.ascontiguousarray(np.stack([cv2.resize(c, (224, 224), interpolation=cv2.INTER_AREA) for c in crops])[..., ::-1])).to(self.dev).permute(0, 3, 1, 2).float() / 255.0
        x = (x - self.mean) / self.std
        with t.no_grad(): c, p = self.m.get_visual_class_and_patch_tokens(x.half())
        e = t.nn.functional.normalize(t.cat([c.float(), p.float().mean(1)], -1), dim=-1); S = (e @ self.T.T).cpu().numpy() * self.scale; n = len(POS_TXT)
        return [float(np.logaddexp.reduce(s[:n]) - np.logaddexp.reduce(s[n:])) for s in S]


class Knn:
    def __init__(self, dev):
        import torch
        from transformers import AutoModel
        self.t = torch; self.dev = dev; self.m = AutoModel.from_pretrained(os.path.expanduser('~/harness_dino/dinov3_vits16')).to(dev).eval().half(); self.st = {}
        self.mean = torch.tensor([0.485, 0.456, 0.406], device=dev).view(1, 3, 1, 1); self.std = torch.tensor([0.229, 0.224, 0.225], device=dev).view(1, 3, 1, 1)

    def store(self, r):
        k = r if r in LORO else 'all'
        if k not in self.st:
            z = np.load(os.path.join(ART, k, 'store18_v3.npz'), allow_pickle=True); keep = np.array([s != r for s in z['src']])
            X = z['X'].astype(np.float32)[keep]; X /= np.maximum(np.linalg.norm(X, axis=1, keepdims=True), 1e-9); self.st[k] = (X, z['y'][keep], int(z['n_things']), len(z['classes']))
        return self.st[k]

    def __call__(self, crops, recs):
        t = self.t; x = t.from_numpy(np.ascontiguousarray(np.stack(crops)[..., ::-1])).to(self.dev).permute(0, 3, 1, 2).float() / 255.0; x = (x - self.mean) / self.std
        with t.no_grad(): h = self.m(pixel_values=x.half()).last_hidden_state[:, 5:].float()
        F = t.nn.functional.normalize(h, dim=-1).view(len(crops), 9, 9, -1)
        E = t.nn.functional.normalize(F[:, 2:7, 3:6].mean((1, 2)), dim=-1).cpu().numpy(); out = []      # rows 2..6 = 1.33 m above .. 0.33 m below the foot (foot at 6.0 rows), middle 3 columns
        for e, r in zip(E, recs):
            X, y, nt, nc = self.store(r); c = X @ e; o = np.argsort(-c)[:10]; w = np.zeros(nc); np.add.at(w, y[o], np.maximum(c[o], 0)); out.append(float(w[:nt].sum() / max(w.sum(), 1e-9)))
        return out


class M2F:
    def __init__(self, dev):
        import torch
        from transformers import Mask2FormerForUniversalSegmentation
        self.t = torch; self.dev = dev; self.m = Mask2FormerForUniversalSegmentation.from_pretrained('facebook/mask2former-swin-large-mapillary-vistas-semantic').to(dev).eval().half()
        self.mean = torch.tensor([0.485, 0.456, 0.406], device=dev).view(1, 3, 1, 1); self.std = torch.tensor([0.229, 0.224, 0.225], device=dev).view(1, 3, 1, 1)
        self.bg = np.zeros(256, bool); self.bg[list(BACKGROUND)] = True

    def labels(self, crops):
        t = self.t; x = t.from_numpy(np.ascontiguousarray(np.stack(crops)[..., ::-1])).to(self.dev).permute(0, 3, 1, 2).float() / 255.0; x = (x - self.mean) / self.std
        with t.no_grad():
            o = self.m(pixel_values=x.half()); cl = o.class_queries_logits.float().softmax(-1)[..., :-1]; mk = o.masks_queries_logits.float().sigmoid()
            seg = t.einsum('bqc,bqhw->bchw', cl, mk); seg = t.nn.functional.interpolate(seg, size=crops[0].shape[:2], mode='bilinear', align_corners=False)
        return seg.argmax(1).cpu().numpy().astype(np.uint8)

    def scores(self, L, spm):
        """L: (384, 384) labels; spm = crop px per metre -> (thing share, hole)"""
        fu, fv = 0.5 * 384, 0.73 * 384; hw = max(1, int(round(spm)))
        a = L[max(0, int(fv - 1.5 * spm)):int(fv + 0.2 * spm) + 1, max(0, int(fu - hw)):int(fu + hw) + 1]; thing = float((~self.bg[a]).mean())
        up = L[max(0, int(fv - 1.0 * spm)):int(fv) + 1, max(0, int(fu - hw)):int(fu + hw) + 1]; dn = L[int(fv):int(fv + 0.5 * spm) + 1, max(0, int(fu - hw)):int(fu + hw) + 1]
        ru, rd = float((up == RAIL).mean()), float((dn == RAIL).mean()); hole = float(np.clip(1.0 - ru / rd, 0, 1)) if rd > 0.02 else 0.0
        return thing, hole


class Owl:
    def __init__(self, dev):
        import torch
        from transformers import Owlv2Processor, Owlv2ForObjectDetection
        self.t = torch; self.dev = dev; n = 'google/owlv2-base-patch16-ensemble'; self.p = Owlv2Processor.from_pretrained(n); self.m = Owlv2ForObjectDetection.from_pretrained(n).to(dev).eval()
        self.ti = self.p(text=[OWL_Q], return_tensors='pt').to(dev)

    def __call__(self, crops, spm):
        t = self.t; px = self.p(images=[np.ascontiguousarray(c[..., ::-1]) for c in crops], return_tensors='pt')['pixel_values'].to(self.dev)
        with t.no_grad(): o = self.m(input_ids=self.ti['input_ids'].repeat(len(crops), 1), attention_mask=self.ti['attention_mask'].repeat(len(crops), 1), pixel_values=px)
        S = o.logits.float().sigmoid().amax(-1).cpu().numpy(); B = o.pred_boxes.float().cpu().numpy(); out = []
        for s, b in zip(S, B):
            k = spm / 384.0; cx, cy = b[:, 0], b[:, 1]; ok = (np.abs(cx - 0.5) <= k * 1.0) & (cy <= 0.73 + 0.2 * k) & (cy >= 0.73 - 2.0 * k)
            out.append(float(s[ok].max()) if ok.any() else 0.0)
        return out


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('out'); ap.add_argument('--cap', type=int, default=12); ap.add_argument('--seed', type=int, default=0); ap.add_argument('--thin', type=int, default=0); a = ap.parse_args()
    os.makedirs(os.path.join(a.out, 'crops'), exist_ok=True)
    S = samples(a.cap, a.seed); print(len(S), 'samples', flush=True)
    C384, C144, SPM, keep = [], [], [], []; cache = os.path.join(a.out, 'crops.npz')
    if os.path.exists(cache):                                                                    # the crops of an earlier start of the same run (same samples)
        z = np.load(cache, allow_pickle=True); C384, C144, SPM = list(z['C384']), list(z['C144']), list(z['SPM']); keep = list(z['keep']); S = []
    for d in S:
        img = cv2.imread(d['img']); rail = cv2.imread(d['rail'], cv2.IMREAD_GRAYSCALE); g = d['geo']
        if img is None or rail is None: continue
        if rail.shape != img.shape[:2]: rail = cv2.resize(rail, (img.shape[1], img.shape[0]), interpolation=cv2.INTER_NEAREST)
        v = g['V_H'] + g['F_FOOT'] / d['z']; s = g['F_PX'] / d['z']; u = rail_centre(rail, v, g)
        if u is None or v >= img.shape[0]: continue
        W = max(96.0, 4.0 * s); c = cut(img, u, v, W, 384); C384.append(c); SPM.append(384.0 * s / W)
        C144.append(cut(img, u, v, 3.0 * s, 144, foot=(0.5, 2.0 / 3.0))); d['u'] = round(u, 1); d['v'] = round(v, 1); keep.append(d)
        cv2.imwrite(os.path.join(a.out, 'crops', f'{len(keep) - 1:05d}.jpg'), c, [cv2.IMWRITE_JPEG_QUALITY, 88])
    if not os.path.exists(cache): np.savez(cache, C384=np.stack(C384), C144=np.stack(C144), SPM=np.array(SPM), keep=np.array(keep, dtype=object))
    S = keep; ix_all = None
    if a.thin:                                                                                   # time cap: every 2nd thing / echo crop, every 4th empty-track crop (fixed by index, not by score)
        cnt = {}; ix = []
        for i, d in enumerate(S):
            k = d['kind'] == 'empty'; cnt[k] = cnt.get(k, 0) + 1
            if (cnt[k] - 1) % (4 if k else 2) == 0: ix.append(i)
        S = [S[i] for i in ix]; C384 = [C384[i] for i in ix]; C144 = [C144[i] for i in ix]; SPM = [SPM[i] for i in ix]; ix_all = ix
    print(len(S), 'crops', flush=True)
    import torch
    dev = 'cuda'; M = dict(dtxt=DTxt(dev), knn=Knn(dev), m2f=M2F(dev), owl=Owl(dev)); print('models loaded', flush=True)
    R = {k: [] for k in ('dtxt', 'knn', 'm2f', 'hole', 'owl')}; B = 8
    for j in range(0, len(S), B):
        c = C384[j:j + B]; R['dtxt'] += M['dtxt'](c); R['knn'] += M['knn'](C144[j:j + B], [rec(d['pk']) for d in S[j:j + B]])
        L = M['m2f'].labels(c)
        for l, spm in zip(L, SPM[j:j + B]): th, ho = M['m2f'].scores(l, spm); R['m2f'].append(th); R['hole'].append(ho)
        for i in range(j, min(j + B, len(S))): R['owl'] += M['owl']([C384[i]], SPM[i])            # one crop at a time: its own px per metre for the box test
        if j % 200 == 0: print(j, flush=True)
    lat = {}                                                                                      # latency per crop, batch 1, 30 crops, after warm-up
    for k in ('dtxt', 'knn', 'm2f', 'owl'):
        f = {'dtxt': lambda i: M['dtxt']([C384[i]]), 'knn': lambda i: M['knn']([C144[i]], [rec(S[i]['pk'])]), 'm2f': lambda i: M['m2f'].scores(M['m2f'].labels([C384[i]])[0], SPM[i]), 'owl': lambda i: M['owl']([C384[i]], SPM[i])}[k]
        for i in range(3): f(i)
        torch.cuda.synchronize(); t0 = time.perf_counter()
        for i in range(30): f(i % len(S))
        torch.cuda.synchronize(); lat[k] = round(1e3 * (time.perf_counter() - t0) / 30, 1)
    lat['hole'] = 'from the m2f labels (+0)'; lat['gpu'] = torch.cuda.get_device_name(0)
    for i, d in enumerate(S):
        d.pop('geo'); d.update({k: round(R[k][i], 5) for k in R}); d['z'] = round(d['z'], 1); d['crop'] = ix_all[i] if a.thin else i
    json.dump(dict(samples=S, latency_ms=lat, prompts=dict(pos=POS_TXT, neg=NEG_TXT, owl=OWL_Q)), open(os.path.join(a.out, 'fardet.json'), 'w', encoding='utf-8'))
    print('latency', lat); print('done')
