"""N2 features on the GPU (under 5 GB, one CPU thread): python features_gpu.py n2_set.pkl outdir --models m2f dino clip siglip [--time]
m2f: v25's segmenter on v25's x4 crop, 65 class probabilities averaged over person boxes; dino / clip / siglip: frozen image features of squares of 3.0 and 1.8 person heights."""
import argparse, json, os, pickle, time
import cv2
import numpy as np
import torch
cv2.setNumThreads(1); torch.set_num_threads(1)
M2F = 'facebook/mask2former-swin-large-mapillary-vistas-semantic'; DINO, CLIP, SIG = 'facebook/dinov2-small', 'openai/clip-vit-base-patch16', 'google/siglip-base-patch16-224'
CACHE = os.path.expanduser('~/n2/hf'); SC, N = 4, 96; FX, FY = 48, 70; F_PX, HK, FH = 4655.0, 4655.0 * 1.7, 10572.0; CTX = (3.0, 1.8)
PERSONS = [19, 20, 21, 22]; POLES = [44, 45, 46, 47, 48, 49, 50, 37]; VEH = list(range(52, 63)); OBJ = [0, 1, 32, 33, 34, 35, 36, 38, 39, 40, 42, 51, 3, 4, 5, 6]
GROUPS = [PERSONS, POLES, OBJ, VEH]
PROMPTS = {
 'a_plain': dict(person=['a photo of a person'], pole=['a photo of a pole', 'a photo of a mast'], low=['a photo of a box', 'a photo of a barrel'], vehicle=['a photo of a vehicle'], nothing=['a photo of an empty railway track']),
 'b_rail': dict(person=['a person standing on a railway track', 'a railway worker in a safety vest'], pole=['a signal post next to a railway track', 'a pole next to a railway track', 'a fence post'], low=['an object lying on a railway track', 'a box next to a railway track', 'a small cabinet next to a railway track'],
                vehicle=['a train on a railway track', 'a truck', 'a car'], nothing=['an empty railway track', 'gravel and rails', 'grass and bushes']),
 'c_lowres': dict(person=['a blurry low resolution photo of a person in the distance', 'a tiny pixelated person'], pole=['a blurry low resolution photo of a pole in the distance', 'a tiny pixelated post'], low=['a blurry low resolution photo of a small object in the distance', 'a tiny pixelated box'],
                  vehicle=['a blurry low resolution photo of a vehicle in the distance', 'a tiny pixelated train'], nothing=['a blurry low resolution photo of an empty railway track', 'a blurry photo of gravel and grass'])}
CLASSES = ['person', 'pole', 'low', 'vehicle', 'nothing']


def seg_crop(p):
    M = np.array([[SC, 0, SC * -(80 - FX) + (SC - 1) / 2], [0, SC, SC * -(110 - FY) + (SC - 1) / 2]], float)
    return cv2.warpAffine(p, M, (N * SC, N * SC), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)


def square(p, hp, k, size=224):
    s = size / (k * hp); y0 = 110 - (0.5 * hp + 0.5 * k * hp); x0 = 80 - 0.5 * k * hp
    return cv2.warpAffine(p, np.array([[s, 0, -s * (x0 + .5) - .5 + s * .5], [0, s, -s * (y0 + .5) - .5 + s * .5]], float), (size, size), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT_101)


def row_tol(Z):
    return 2 * 3.7 + 2.0 + FH * max(5.0, .03 * Z) / (Z * Z)


def boxsum(S, w, h):
    """mean over a w x h box standing on each pixel (bottom centre), torch (C, H, W)"""
    import torch.nn.functional as F
    x = F.pad(S[None], (w // 2, w - 1 - w // 2, h - 1, 0), mode='replicate'); return F.avg_pool2d(x, (h, w), 1)[0]


class Seg:
    def __init__(self):
        from transformers import AutoImageProcessor, Mask2FormerForUniversalSegmentation
        pr = AutoImageProcessor.from_pretrained(M2F); f = lambda v: torch.tensor(v).view(1, 3, 1, 1).cuda(); self.mean, self.std = f(pr.image_mean), f(pr.image_std)
        self.m = Mask2FormerForUniversalSegmentation.from_pretrained(M2F).cuda().half().eval()

    def maps(self, crops):
        x = torch.from_numpy(np.stack(crops)[..., ::-1].copy()).cuda().permute(0, 3, 1, 2).float() / 255
        o = self.m(pixel_values=((x - self.mean) / self.std).half()); c = o.class_queries_logits.float().softmax(-1)[..., :-1]; s = torch.einsum('bqc,bqhw->bchw', c, o.masks_queries_logits.float().sigmoid())
        return s / s.sum(1, keepdim=True).clamp(min=1e-6)

    def feats(self, S, hp):
        Z = HK / hp; w, h = max(1, int(round(.35 * hp)) | 1), max(2, int(round(.9 * hp))); B = boxsum(S, w, h); tv, tu = row_tol(Z), 1.6 * F_PX / Z
        g = B[:, int(max(0, round(FY - tv))):int(min(N - 1, round(FY + tv))) + 1, int(max(0, round(FX - tu))):int(min(N - 1, round(FX + tu))) + 1]; ps = g[PERSONS].sum(0); k = int(ps.argmax()); gw = ps.shape[1]
        r = lambda dv0, dv1, du: B[:, FY - dv0:FY + dv1 + 1, FX - du:FX + du + 1].flatten(1)            # near gate: the expected placement error
        near = r(3, 3, 2); y0, y1, hw = max(0, int(FY - 1.3 * hp)), min(N, int(FY + .3 * hp) + 1), int(1.2 * hp); ring = S[:, y0:y1, max(0, FX - hw):FX + hw + 1].flatten(1).mean(1)
        return dict(v25=float(ps.max()), near_mean=near.mean(1), near_max=near.max(1).values, best=g[:, k // gw, k % gw], ring=ring, gate_max=g.flatten(1).max(1).values)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('set'); ap.add_argument('out'); ap.add_argument('--models', nargs='+'); ap.add_argument('--time', action='store_true'); ap.add_argument('--ages', type=int, default=5); a = ap.parse_args()
    S = pickle.load(open(a.set, 'rb')); os.makedirs(a.out, exist_ok=True)
    J = []                                                                  # (sample, age, flip)
    for i, s in enumerate(S):
        J += [(i, 0, 0), (i, 0, 1)] if s.get('split') == 'train' else [(i, k, 0) for k in range(min(a.ages, len(s['patches'])))]
    get = lambda j: S[j[0]]['patches'][j[1]][:, ::-1].copy() if j[2] else S[j[0]]['patches'][j[1]]
    np.save(os.path.join(a.out, 'index.npy'), np.array(J)); log = {}
    ten = lambda ims, mean, std: ((torch.from_numpy(np.stack(ims)[..., ::-1].copy()).cuda().permute(0, 3, 1, 2).float() / 255 - torch.tensor(mean).view(1, 3, 1, 1).cuda()) / torch.tensor(std).view(1, 3, 1, 1).cuda()).half()
    with torch.no_grad():
        for m in a.models:
            t0 = time.time(); out = []; G = []
            if m == 'm2f':
                net = Seg(); run = net.maps; prep = lambda j: seg_crop(get(j))
            else:
                from transformers import AutoModel, AutoTokenizer
                name = dict(dino=DINO, clip=CLIP, siglip=SIG)[m]; net = AutoModel.from_pretrained(name, cache_dir=None if m == 'dino' else CACHE).cuda().half().eval()
                mean, std = dict(dino=([.485, .456, .406], [.229, .224, .225]), clip=([.48145466, .4578275, .40821073], [.26862954, .26130258, .27577711]), siglip=([.5] * 3, [.5] * 3))[m]

                def run(ims, mean=mean, std=std):
                    x = ten(ims, mean, std)
                    if m == 'dino':
                        h = net(pixel_values=x).last_hidden_state; t = h[:, 1:].view(len(x), 16, 16, -1); return h[:, 0], t
                    o = net.get_image_features(pixel_values=x); return o if torch.is_tensor(o) else o.pooler_output
                if m != 'dino':
                    tk = AutoTokenizer.from_pretrained(name, cache_dir=CACHE); Tx = {}
                    for ps, d in PROMPTS.items():
                        E = []
                        for c in CLASSES:
                            q = tk(d[c], return_tensors='pt', padding='max_length' if m == 'siglip' else True, **({'max_length': 64, 'truncation': True} if m == 'siglip' else {})).to('cuda'); e = net.get_text_features(**q); e = e if torch.is_tensor(e) else e.pooler_output
                            e = e.float(); e = e / e.norm(dim=-1, keepdim=True); e = e.mean(0); E.append((e / e.norm()).cpu().numpy())
                        Tx[ps] = np.stack(E)
                    np.savez(os.path.join(a.out, m + '_text.npz'), scale=float(net.logit_scale.exp()), bias=float(getattr(net, 'logit_bias', torch.zeros(1))), **Tx)
            ctxs = [None] if m == 'm2f' else CTX; res = {c: [] for c in ctxs}
            for c in ctxs:
                for k in range(0, len(J), 16):
                    b = J[k:k + 16]; ims = [prep(j) if c is None else square(get(j), S[j[0]]['size'], c) for j in b]; o = run(ims)
                    if m == 'm2f':
                        for j, s in zip(b, o):
                            f = net.feats(s, S[j[0]]['size']); res[c].append(np.concatenate([[f['v25']]] + [f[q].cpu().numpy() for q in ('near_mean', 'near_max', 'best', 'ring', 'gate_max')]).astype(np.float32))
                            if not j[2]:
                                G.append(torch.stack([s[g].sum(0) for g in GROUPS]).half().cpu().numpy())
                    elif m == 'dino':                                            # CLS + mean of the patches over the person box
                        for q, j in enumerate(b):
                            kk = 16 / c; x0, x1 = int(8 - .3 * kk), int(np.ceil(8 + .3 * kk)); y1 = int(np.ceil((.5 + .5 * c) * kk)); y0 = int((.5 + .5 * c - 1) * kk); t = o[1][q, y0:y1, x0:x1].reshape(-1, o[1].shape[-1]).float().mean(0); res[c].append(torch.cat([o[0][q].float(), t]).cpu().numpy().astype(np.float32))
                    else:
                        res[c].append(o.float().cpu().numpy())
            for c, r in res.items():
                np.save(os.path.join(a.out, m + ('' if c is None else f'_{c}') + '.npy'), np.stack(r) if m in ('m2f', 'dino') else np.concatenate(r))
            if G:
                np.save(os.path.join(a.out, 'm2f_groups.npy'), np.stack(G))
            wall = time.time() - t0; tm = {}
            if a.time or True:
                for bs in (1, 4):
                    ims = [prep(J[q]) if m == 'm2f' else square(get(J[q]), S[J[q][0]]['size'], CTX[0]) for q in range(bs)]; d = []
                    for _ in range(12):
                        torch.cuda.synchronize(); t1 = time.time(); run(ims); torch.cuda.synchronize(); d.append((time.time() - t1) / bs * 1000)
                    tm[bs] = round(float(np.median(d[2:])), 1)
            log[m] = dict(wall_s=round(wall), crops=len(J) * len(ctxs), ms_per_crop=tm, peak_gb=round(torch.cuda.max_memory_allocated() / 2 ** 30, 2)); print(m, log[m], flush=True); del net; torch.cuda.empty_cache(); torch.cuda.reset_peak_memory_stats()
    json.dump(log, open(os.path.join(a.out, 'cost_' + '_'.join(a.models) + '.json'), 'w'), indent=1)


if __name__ == '__main__':
    main()
