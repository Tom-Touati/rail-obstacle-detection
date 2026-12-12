"""Step 13, direction A: Alpha-CLIP (crop + alpha mask of the region) against plain CLIP and the red ring, on the clean calibration set of step 8.
    python alpha13.py set  S8_DIR OUT_DIR MODEL CKPT      (GPU)  S8_DIR holds calib8_meta.json of calib8_set.py; MODEL = ViT-B/16 | ViT-L/14
    python alpha13.py eval S8_DIR OUT_DIR TAG...           table per size bin (TAG = b16, l14 ...: OUT_DIR/alpha13_<TAG>.npz)
Alpha-CLIP: the authors' code (github.com/SunzeY/AlphaCLIP, Apache-2.0) and their released checkpoints (model-zoo.md, Google Drive; "intended and
licensed for research use only", data CC BY-NC 4.0). The ViT-B/16 and ViT-L/14 variants keep OpenAI CLIP's text encoder. Nothing is trained here.
Views (all on the crops of calib8_set.crops; region as there: 'o' = the labelled box cut to our band for positives and the band's stretch for
negatives = UPPER BOUND, the region is known; 'b' = the band's stretch for everything = what a radar row can draw without knowing the thing):
  a1o a1b a1f   today's crop, alpha = region o / region b / all ones          a2o a2b a2f   the same with 2 x context
  a1p a2p       plain CLIP of the same weights family through Alpha-CLIP's own code path is NOT possible (the alpha conv is always on);
                the plain and ring columns are the stored embeddings of calib8_set.py (HF openai/clip-vit-base-patch16): plain1, ell1o, ell1b
Scores as calib8_eval.py: P = softmax(100 cos) over class + background prompts; right = best prompt is the thing's class with p >= 0.5;
AUC of o = log(sum p class / sum p background) against the clean negatives (clear, parallel, switch, branch) of the size bin.
Timing of one batch of 4 crops is printed by `set`. Never reads evaluate.py."""
import json, os, sys, time

import numpy as np

NEG = ('clear', 'parallel', 'switch', 'branch'); TAU = 0.5; MEAN = (0.48145466, 0.4578275, 0.40821073); STD = (0.26862954, 0.26130258, 0.27577711)


class Alpha:
    """Alpha-CLIP image encoder: crops (n, 224, 224, 3) BGR uint8 + alpha (n, 224, 224) in 0..1 -> unit embeddings"""
    def __init__(self, model, ckpt):
        import torch, alpha_clip
        self.t = torch; self.m, _ = alpha_clip.load(model, alpha_vision_ckpt_pth=ckpt, device='cuda'); self.m = self.m.eval(); self.ac = alpha_clip
        self.mean = torch.tensor(MEAN, device='cuda').view(1, 3, 1, 1); self.std = torch.tensor(STD, device='cuda').view(1, 3, 1, 1)

    def text(self, txt):
        with self.t.no_grad(): e = self.m.encode_text(self.ac.tokenize(txt).cuda()).float()
        return self.t.nn.functional.normalize(e, dim=-1).cpu().numpy()

    def encode(self, crops, alphas, bs=64):
        out = []; t = self.t
        for i in range(0, len(crops), bs):
            x = t.from_numpy(np.ascontiguousarray(np.stack(crops[i:i + bs])[..., ::-1])).cuda().permute(0, 3, 1, 2).float() / 255.0; x = (x - self.mean) / self.std
            a = (t.from_numpy(np.stack(alphas[i:i + bs]).astype(np.float32)).cuda()[:, None] - 0.5) / 0.26
            with t.no_grad(): e = self.m.visual(x.half(), a.half()).float()
            out.append(t.nn.functional.normalize(e, dim=-1).cpu().numpy())
        return np.concatenate(out) if out else np.zeros((0, 512), np.float32)


def prompts():
    from variants import naming as N
    from variants.veto import SWITCH, CROSS
    bg = N.BACK + list(SWITCH) + list(CROSS); names = list(N.CLASSES) + ['_bg%d' % i for i in range(len(bg))]
    return names, [f'a photo of a {N.CLASSES[n]} on a railway track' for n in N.CLASSES] + [f'a photo of {b}' for b in bg]


def auc(pos, neg):
    pos, neg = np.asarray(pos, float), np.asarray(neg, float)
    if len(pos) < 2 or len(neg) < 2: return None
    a = np.concatenate([pos, neg]); r = a.argsort().argsort() + 1.0
    return float((r[:len(pos)].sum() - len(pos) * (len(pos) + 1) / 2) / (len(pos) * len(neg)))


def do_set(s8, od, model, ckpt, tag):
    import calib8_set as C8
    from variants import highlight as HL
    M = json.load(open(os.path.join(s8, 'calib8_meta.json'), encoding='utf-8')); REAL, I, T = C8.index(); C8._I.update(I)
    A = Alpha(model, ckpt); names, txt = prompts(); TT = A.text(txt); V = ('a1o', 'a1b', 'a1f', 'a2o', 'a2b', 'a2f'); E = {v: [] for v in V}; cur = (None,)
    for i in range(0, len(M), 64):
        cr = {1: [], 2: []}; al = {v: [] for v in V}
        for x in M[i:i + 64]:
            if cur[0] != x['img']: im = C8.read(x['img']); m = C8.mask_of(x['stem']); cur = (x['img'], im, m)
            G = C8.geometry(x, cur[2]); b1 = G['b1']
            for c in (1, 2):
                bx = HL.ctx_box(b1, c); cr[c].append(HL.cut(cur[1], bx)); al[f'a{c}o'].append(HL.alpha_of(bx, G['ro'])); al[f'a{c}b'].append(HL.alpha_of(bx, G['rb'])); al[f'a{c}f'].append(np.ones((224, 224), np.float32))
        for v in V: E[v].append(A.encode(cr[int(v[1])], al[v]).astype(np.float16))
        if i % 640 == 0: print(i, flush=True)
    np.savez_compressed(os.path.join(od, f'alpha13_{tag}.npz'), names=np.array(names), T=TT, **{v: np.concatenate(e) for v, e in E.items()})
    c = [np.zeros((224, 224, 3), np.uint8)] * 4; a = [np.ones((224, 224), np.float32)] * 4; A.encode(c, a); A.t.cuda.synchronize(); t = time.time()
    for _ in range(20): A.encode(c, a)
    A.t.cuda.synchronize(); print(f'{model}: {(time.time() - t) / 20 * 1000:.1f} ms per batch of 4 crops (fp16, this GPU, shared)')


def table(M, names, cols, split, out):
    isbg = np.array([n.startswith('_') for n in names]); bins = (1, 2, 3, 4, 5); L = ['8-12', '12-20', '20-40', '40-80', '80+']
    grp = {'person': lambda x: x['cat'] == 'positive' and x['cls'] == 'person' and x.get('assoc') == 'band', 'object': lambda x: x['cat'] == 'positive' and x['cls'] != 'person' and x.get('assoc') == 'band',
           'pole (OSDaR23)': lambda x: x['cat'] == 'pole', 'person (OSDaR23, beside the band)': lambda x: x['cat'] == 'positive' and x['cls'] == 'person' and x['src'] == 'osdar'}
    out.append(f'\n{split}: share named right / AUC of the object score against the clean negatives, per px per metre ({" | ".join(L)})\n'); out.append('| crop | ' + ' | '.join(grp) + ' | named on clear | named on switch + branch |'); out.append('|---|' + '---|' * (len(grp) + 2))
    idx = lambda f, b: [i for i, x in enumerate(M) if x['split'] == split and x['bin'] == b and f(x)]
    out.append('| n | ' + ' | '.join(' / '.join(str(len(idx(g, b))) for b in bins) for g in grp.values()) + ' | ' + ' / '.join(str(len(idx(lambda x: x['cat'] == 'clear', b))) for b in bins) + ' | ' + ' / '.join(str(len(idx(lambda x: x['cat'] in ('switch', 'branch'), b))) for b in bins) + ' |')
    for label, E, T in cols:
        Lg = 100 * E.astype(np.float32) @ T.T; P = np.exp(Lg - Lg.max(1, keepdims=True)); P /= P.sum(1, keepdims=True); k = P.argmax(1); named = (~isbg[k]) & (P.max(1) >= TAU); o = np.log(P[:, ~isbg].sum(1) + 1e-9) - np.log(P[:, isbg].sum(1) + 1e-9); cells = []
        for g in grp.values():
            c = []
            for b in bins:
                pos = idx(g, b); neg = idx(lambda x: x['cat'] in NEG, b)
                if not pos: c.append('-'); continue
                a = auc(o[pos], o[neg]); c.append(f"{100 * np.mean([named[i] and names[k[i]] == M[i]['cls'] for i in pos]):.0f}" + ('' if a is None else f' ({a:.2f})'))
            cells.append(' / '.join(c))
        for cats in (('clear',), ('switch', 'branch')):
            cells.append(' / '.join((lambda J: f'{100 * named[J].mean():.0f}' if J else '-')(idx(lambda x: x['cat'] in cats, b)) for b in bins))
        out.append(f'| {label} | ' + ' | '.join(cells) + ' |')


def do_eval(s8, od, tags):
    M = json.load(open(os.path.join(s8, 'calib8_meta.json'), encoding='utf-8')); Z = np.load(os.path.join(s8, 'calib8_emb.npz')); T0 = Z['T'].astype(np.float32); names = [str(n) for n in Z['names']]
    cols = [('plain CLIP B/16 (today)', Z['plain1'], T0), ('red ring on the labelled region (upper bound)', Z['ell1o'], T0), ('red ring on the band stretch', Z['ell1b'], T0), ('plain, 2 x context', Z['plain2'], T0)]
    lab = dict(a1o='alpha = labelled region (upper bound)', a1b='alpha = band stretch', a1f='alpha = all ones', a2o='2 x context, alpha = labelled region (upper bound)', a2b='2 x context, alpha = band stretch', a2f='2 x context, alpha = all ones')
    for t in tags:
        A = np.load(os.path.join(od, f'alpha13_{t}.npz')); assert [str(n) for n in A['names']] == names
        if A['T'].shape == T0.shape: print(f'{t}: text embeddings against the stored HF CLIP ones: min cosine {float((A["T"] * T0).sum(1).min()):.4f}')
        cols += [(f'Alpha-CLIP {t}, {lab[v]}', A[v], A['T'].astype(np.float32)) for v in lab]
    out = []
    for sp in ('DEV', 'HELD'): table(M, names, cols, sp, out)
    s = '\n'.join(out); print(s); open(os.path.join(od, 'alpha13_table.md'), 'w', encoding='utf-8').write(s + '\n')


if __name__ == '__main__':
    if sys.argv[1] == 'set': do_set(sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5], sys.argv[6])
    else: do_eval(sys.argv[2], sys.argv[3], sys.argv[4:])
