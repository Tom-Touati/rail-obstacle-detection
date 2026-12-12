"""Step 13: the general classifier on what contrast13.py segments, the promptable segmenter, and the DINOv2 contrast channel (GPU).
    python cls13.py run FRAMES_DIR ECHO.json LABELS.json OUT_DIR [first last]   ride13.run with the networks hooked in -> OUT_DIR/cls13.pkl (+ ride13 records)
    python cls13.py table OUT_DIR LABELS.json                                   tables per range bin
    python cls13.py dino FRAMES_DIR ECHO.json OUT_DIR [first last]              the contrast with a DINOv2 patch-feature channel added (no classifier)
Environment: A13_B16 / A13_L14 = Alpha-CLIP checkpoints (official release, research-only licence); SAM13=1 adds SAM (facebook/sam-vit-base, Apache-2.0,
official Meta weights from Hugging Face) prompted with the contrast peak and the piece's box on the enlarged crop; DINO13=1 adds a DINOv2 ViT-S/14
patch-feature channel to the contrast (1 - the larger cosine to the patches D m to the left and to the right, on the crop enlarged UPD times).
Views per picture and echo (crop side SD m, 224 px; 'person' is one of the 14 class prompts beside 8 background prompts, as everywhere):
  sys      plain CLIP, crop at the place the system gives the echo (what the system has today: the thing's place in the crop is not known)
  pc       plain CLIP, crop centred on the segmented piece          ring   + thin red ellipse around the piece
  a_thr / a_gc / a_sam / a_box    Alpha-CLIP, same crop, alpha = the threshold piece / its GrabCut / its SAM mask / the piece's box
  a_one    Alpha-CLIP, same crop, alpha all ones                    *_2    the same with 2 x context
  fc_pc, fc_ring, fc_a   the far crop's piece that the system's order rule gave the echo (a 0.7 m x 1.9 m box on its foot point): a region the system has
  lab_pc, lab_ring, lab_a (by-eye label box of the echo's own worker: UPPER BOUND, the region is known), pictures with labels only
  *_m      the same on the registered mean of the last pictures instead of the single picture
Never reads evaluate.py."""
import json, os, pickle, sys, time

import cv2
import numpy as np

import contrast13 as C
import ride13 as R13

SD = 2.8; TAU = 0.5; LEAN = bool(os.environ.get('B13_LEAN'))      # LEAN: single-picture views only, and only for the workers' and switch-2 echoes on labelled pictures and the tripod echo after picture 460


def view(img, cx, cy, sd):
    """square of side sd m centred at metric pixel (cx, cy) of a metric crop -> 224 px, and the map from metric px to crop px"""
    n = sd * C.G; k = 224.0 / n; M = np.float32([[k, 0, -(cx - n / 2) * k], [0, k, -(cy - n / 2) * k]])
    return cv2.warpAffine(img, M, (224, 224), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE), M


def warp_mask(m, M):
    return cv2.warpAffine(m.astype(np.float32), M, (224, 224), flags=cv2.INTER_LINEAR)


def ring(c, M, box):
    x0, y0 = M[0, 0] * box[0] + M[0, 2], M[1, 1] * box[1] + M[1, 2]; x1, y1 = M[0, 0] * box[2] + M[0, 2], M[1, 1] * box[3] + M[1, 2]; out = c.copy()
    cv2.ellipse(out, (int((x0 + x1) / 2), int((y0 + y1) / 2)), (max(9, int(0.75 * (x1 - x0)) + 4), max(9, int(0.6 * (y1 - y0)) + 4)), 0, 0, 360, (0, 0, 255), 2, cv2.LINE_AA); return out


class Nets:
    def __init__(self):
        import torch
        from transformers import CLIPModel
        import alpha13
        self.t = torch; self.names, txt = alpha13.prompts(); self.A = {}; self.ms = {}
        for tag, env, name in (('b16', 'A13_B16', 'ViT-B/16'), ('l14', 'A13_L14', 'ViT-L/14')):
            if os.environ.get(env): a = alpha13.Alpha(name, os.environ[env]); self.A[tag] = (a, a.text(txt))
        self.clip = CLIPModel.from_pretrained('openai/clip-vit-base-patch16').cuda().half().eval(); self.T = self.A['b16'][1]                    # the same text encoder (checked in alpha13.py: cosine 1.0000)
        self.mean = torch.tensor(alpha13.MEAN, device='cuda').view(1, 3, 1, 1); self.std = torch.tensor(alpha13.STD, device='cuda').view(1, 3, 1, 1)
        self.sam = self.dino = None
        if os.environ.get('SAM13'):
            from transformers import SamModel, SamProcessor
            d = os.environ.get('B13_HF'); self.sam = SamModel.from_pretrained('facebook/sam-vit-base', cache_dir=d).cuda().eval(); self.samp = SamProcessor.from_pretrained('facebook/sam-vit-base', cache_dir=d)
        if os.environ.get('DINO13'):
            from transformers import AutoModel
            self.dino = AutoModel.from_pretrained('facebook/dinov2-small').cuda().half().eval()

    def tick(self, k, t): self.t.cuda.synchronize(); self.ms.setdefault(k, []).append(1000 * (time.perf_counter() - t))

    def plain(self, crops):
        t = self.t; t0 = time.perf_counter(); x = t.from_numpy(np.ascontiguousarray(np.stack(crops)[..., ::-1])).cuda().permute(0, 3, 1, 2).float() / 255.0; x = (x - self.mean) / self.std
        with t.no_grad(): e = self.clip.get_image_features(pixel_values=x.half())
        e = e if hasattr(e, 'norm') else e.pooler_output; e = t.nn.functional.normalize(e.float(), dim=-1).cpu().numpy(); self.tick('clip', t0); return e

    def alpha(self, tag, crops, alphas):
        t0 = time.perf_counter(); e = self.A[tag][0].encode(crops, alphas); self.tick('alpha_' + tag, t0); return e

    def probs(self, e, T=None):
        L = 100 * e @ (self.T if T is None else T).T; P = np.exp(L - L.max(1, keepdims=True)); return P / P.sum(1, keepdims=True)

    def sam_mask(self, bgr, box, pt, up=6):
        """SAM on the metric crop enlarged `up` times around the piece (window 5.5 m), prompt = point + box -> mask on the metric grid"""
        t = self.t; t0 = time.perf_counter(); n = C.H; cx = int(np.clip(0.5 * (box[0] + box[2]), n / 2, C.W - n / 2)); x0 = cx - n // 2; sub = cv2.resize(bgr[:, x0:x0 + n], None, fx=up, fy=up, interpolation=cv2.INTER_CUBIC)
        b = [[(box[0] - x0 - 3) * up, (box[1] - 3) * up, (box[2] - x0 + 3) * up, (box[3] + 3) * up]]; p = [[[(pt[0] - x0) * up, pt[1] * up]]]
        inp = self.samp(images=sub[..., ::-1].copy(), input_boxes=[b], input_points=[p], return_tensors='pt').to('cuda')
        with t.no_grad(): o = self.sam(**inp)
        m = self.samp.image_processor.post_process_masks(o.pred_masks.cpu(), inp['original_sizes'].cpu(), inp['reshaped_input_sizes'].cpu())[0][0]; k = int(o.iou_scores[0, 0].argmax())
        mm = cv2.resize(m[k].numpy().astype(np.uint8), (n, n), interpolation=cv2.INTER_AREA) > 0; out = np.zeros((C.H, C.W), bool); out[:, x0:x0 + n] = mm; self.tick('sam', t0); return out

    def dino_res(self, bgr, up=4):
        """DINOv2 patch features of the enlarged metric crop: 1 - the larger cosine to the patches D m to the left / right, smallest over the scales D -> (H, W)"""
        t = self.t; t0 = time.perf_counter(); hh, ww = (C.H * up) // 14 * 14, (C.W * up) // 14 * 14; im = cv2.resize(bgr, (ww, hh), interpolation=cv2.INTER_CUBIC)
        x = t.from_numpy(np.ascontiguousarray(im[..., ::-1])).cuda().permute(2, 0, 1)[None].float() / 255.0; x = (x - t.tensor([0.485, 0.456, 0.406], device='cuda').view(1, 3, 1, 1)) / t.tensor([0.229, 0.224, 0.225], device='cuda').view(1, 3, 1, 1)
        with t.no_grad(): f = self.dino(pixel_values=x.half()).last_hidden_state[0, 1:].float()
        f = t.nn.functional.normalize(f, dim=-1).view(hh // 14, ww // 14, -1); res = None; ppm = C.G * up / 14.0
        for d in C.DS:
            k = max(1, int(round(d * ppm))); c = t.zeros(f.shape[:2], device='cuda'); c[:, k:-k] = t.maximum((f[:, k:-k] * f[:, 2 * k:]).sum(-1), (f[:, k:-k] * f[:, :-2 * k]).sum(-1)); c[:, :k] = 1; c[:, -k:] = 1
            r = 1 - c; res = r if res is None else t.minimum(res, r)
        out = cv2.resize(res.cpu().numpy(), (C.W, C.H), interpolation=cv2.INTER_LINEAR); self.tick('dino', t0); return out


def run(fd, ef, labf, od, a=0, b=10 ** 9):
    N = Nets(); LAB = json.load(open(labf, encoding='utf-8'))['boxes']; out = {}
    if N.dino is not None: C.EXTRA = N.dino_res

    def hook(i, e, o, r, P):
        V = {}; AL = {}; L = LAB.get(str(i)); own = L and L.get(R13.ROLE.get(e['id']))
        if LEAN and not ((e['id'] in ('r1', 'r2', 'r3') and L is not None) or (e['id'] == 'r0' and i > 460)):
            if (i, e['id']) in KEEP: r['keep'] = dict(o, views={}, alphas={})
            return           # the classifier only where it is scored
        def add(name, img, cx, cy, sd, alpha=None, rbox=None):
            c, M = view(img, cx, cy, sd)
            if rbox is not None: c = ring(c, M, rbox)
            V[name] = c
            if alpha is not None: AL[name] = np.ones((224, 224), np.float32) if isinstance(alpha, str) else warp_mask(alpha, M)
        for sfx, img in ((('', o['crop']),) if LEAN else (('', o['crop']), ('_m', o['mean']))):
            m_ = sfx == '_m'; add('sys' + sfx, img, C.col(0.0), C.row(0.9), SD); add('sys_a' + sfx, img, C.col(0.0), C.row(0.9), SD, 'one')
            if P:
                p = P[0]; bx = p['box']; cx, cy = 0.5 * (bx[0] + bx[2]), 0.5 * (bx[1] + bx[3]); bm = np.zeros((C.H, C.W), bool); bm[bx[1]:bx[3], bx[0]:bx[2]] = True
                if not m_ and N.sam is not None and e['id'][0] != 'v':
                    yy, xx = np.nonzero(p['mask']); za = o['za'][yy, xx]; j = int(za.argmax()); sm = N.sam_mask(o['mean'], bx, (xx[j], yy[j])); r['sam'] = np.packbits(sm); r['sam_h'] = C.shape(sm)['h'] if sm.any() else 0.0
                for c2, sd in (('', SD), ('_2', 2 * SD)):
                    add('pc' + c2 + sfx, img, cx, cy, sd); add('a_thr' + c2 + sfx, img, cx, cy, sd, p['mask'])
                    if m_: continue
                    add('ring' + c2, img, cx, cy, sd, rbox=bx); add('a_box' + c2, img, cx, cy, sd, bm); add('a_one' + c2, img, cx, cy, sd, 'one')
                    if 'gc' in r: add('a_gc' + c2, img, cx, cy, sd, R13.unpack(r['gc']))
                    if 'sam' in r and R13.unpack(r['sam']).any(): add('a_sam' + c2, img, cx, cy, sd, R13.unpack(r['sam']))
            if e.get('body'):                                                                    # the far crop's piece the order rule gave this echo (the system's own region): a 0.7 m x 1.9 m box standing on its foot point
                bu, bv = e['body'][:2]; bx = R13.to_metric([bu - 0.35 * e['s'], bv - 1.9 * e['s'], bu + 0.35 * e['s'], bv], r['place']); cx, cy = 0.5 * (bx[0] + bx[2]), 0.5 * (bx[1] + bx[3]); bm = R13.box_mask(bx)
                for c2, sd in (('', SD), ('_2', 2 * SD)):
                    add('fc_pc' + c2 + sfx, img, cx, cy, sd); add('fc_a' + c2 + sfx, img, cx, cy, sd, bm)
                    if not m_: add('fc_ring' + c2, img, cx, cy, sd, rbox=bx)
            if own:
                bx = R13.to_metric(own, r['place']); cx, cy = 0.5 * (bx[0] + bx[2]), 0.5 * (bx[1] + bx[3]); bm = R13.box_mask(bx)
                for c2, sd in (('', SD), ('_2', 2 * SD)):
                    add('lab_pc' + c2 + sfx, img, cx, cy, sd); add('lab_a' + c2 + sfx, img, cx, cy, sd, bm)
                    if not m_: add('lab_ring' + c2, img, cx, cy, sd, rbox=bx)
        res = {}; pl = [k for k in V if k not in AL]; al = list(AL)
        if pl:
            for k, p in zip(pl, N.probs(N.plain([V[k] for k in pl]))): res[k] = p.astype(np.float16)
        for tag in N.A:
            if al:
                for k, p in zip(al, N.probs(N.alpha(tag, [V[k] for k in al], [AL[k] for k in al]), N.A[tag][1])): res[f'{k}|{tag}'] = p.astype(np.float16)
        out[(i, e['id'])] = res
        if os.environ.get('B13_KEEP') and (i, e['id']) in KEEP: r['keep'] = dict(o, views={k: V[k] for k in V}, alphas=AL)

    KEEP = set()
    if os.environ.get('B13_KEEP'): KEEP = {(int(x.split(':')[0]), x.split(':')[1]) for x in os.environ['B13_KEEP'].split(',')}
    R13.run(fd, ef, od, a, b, hook=hook); ms = {k: (round(float(np.median(v)), 1), round(float(np.percentile(v, 95)), 1), len(v)) for k, v in N.ms.items()}; print('network ms per call, median / p95 / calls (T4, shared):', ms)
    pickle.dump(dict(P=out, names=N.names, ms=ms), open(os.path.join(od, os.environ.get('B13_OUT', 'ride13') + '_cls.pkl'), 'wb'))


def table(od, labf, name='ride13'):
    D = pickle.load(open(os.path.join(od, name + '.pkl'), 'rb')); K = pickle.load(open(os.path.join(od, name + '_cls.pkl'), 'rb')); LAB = json.load(open(labf, encoding='utf-8'))['boxes']; names = K['names']; ip = names.index('person'); isbg = np.array([n.startswith('_') for n in names])
    S = {(x['i'], x['id']): x for x in R13.score(D['rec'], LAB)}; views = sorted({k for v in K['P'].values() for k in v}); out = [f"network ms per call (median, p95, calls): {K['ms']}"]
    bins = [(700, 850), (600, 700), (500, 600), (450, 500), (385, 450)]; out.append("\nWorkers (echoes r3 near, r1 far; labelled pictures 215-453). Per range bin of the echo: share of pictures named 'person' (best prompt, p >= 0.5) / median p(person) [pictures that have the view's region]. Views on a segmented piece are counted over ALL pictures of the bin (no piece = not named) and, in brackets, over the pictures whose best piece sits on the echo's own worker.\n")
    out.append('| view | ' + ' | '.join(f'{a}-{b} m' for a, b in bins) + ' |'); out.append('|---|' + '---|' * len(bins))
    X = {(a, b): [k for k, x in S.items() if x['id'] in ('r3', 'r1') and x['lab'] and a <= x['z'] < b] for a, b in bins}; out.append('| pictures (best piece on the own worker) | ' + ' | '.join(f"{len(X[b])} ({sum(S[k].get('own_best', False) for k in X[b])})" for b in bins) + ' |')
    for v in views:
        cells = []
        for b in bins:
            ks = [k for k in X[b] if k in K['P']]; P = [K['P'][k].get(v) for k in ks]; nm = [p is not None and int(p.argmax()) == ip and float(p[ip]) >= TAU for p in P]; pp = [float(p[ip]) for p in P if p is not None]
            on = [n for n, k in zip(nm, ks) if S[k].get('own_best', False)] if not v.startswith(('sys', 'lab', 'fc')) else None
            cells.append(f"{100 * np.mean(nm):.0f} % / {np.median(pp) if pp else float('nan'):.2f} [{len(pp)}]" + (f" ({100 * np.mean(on):.0f} %)" if on else ''))
        out.append(f'| {v} | ' + ' | '.join(cells) + ' |')
    out.append("\nWhere no person stands at the echo: share of pictures in which the view names ANY class (p >= 0.5) / names 'person'. Switch-2 echo, clear virtual places, and for the tripod echo the pictures before 400 m (tripod hidden; the piece is usually a worker 55-80 m nearer).\n")
    grp = (('switch-2 echo, piece not on a worker', lambda x: x['id'] == 'r2' and not x.get('best_on', False)), ('switch-2 echo, piece on a worker beyond it', lambda x: x['id'] == 'r2' and x.get('best_on', False)), ('clear track (virtual)', lambda x: x['id'][0] == 'v' and not x.get('best_on', False)), ('tripod echo 400+ m', lambda x: x['id'] == 'r0' and x['z'] >= 400), ('tripod echo 150-400 m', lambda x: x['id'] == 'r0' and x['z'] < 400))
    out.append('| view | ' + ' | '.join(g[0] for g in grp) + ' |'); out.append('|---|' + '---|' * len(grp)); out.append('| pictures | ' + ' | '.join(str(sum(f(x) and k in K['P'] for k, x in S.items())) for _, f in grp) + ' |')
    for v in views:
        if v.startswith('lab'): continue
        cells = []
        for _, f in grp:
            P = [K['P'][k].get(v) for k, x in S.items() if f(x) and k in K['P']]; n = len(P)
            cells.append(f"{100 * np.mean([p is not None and (not isbg[int(p.argmax())]) and float(p.max()) >= TAU for p in P]):.0f} / {100 * np.mean([p is not None and int(p.argmax()) == ip and float(p[ip]) >= TAU for p in P]):.0f} %" if n else '-')
        out.append(f'| {v} | ' + ' | '.join(cells) + ' |')
    s = '\n'.join(out); print(s); open(os.path.join(od, name + '_cls_table.md'), 'w', encoding='utf-8').write(s + '\n')


def run_dino(fd, ef, od, a=0, b=10 ** 9):
    """the contrast alone with the DINOv2 channel added (no classifier): -> OUT_DIR/ride13_dino.pkl, read with `ride13.py table OUT_DIR LABELS ride13_dino`"""
    import torch
    from transformers import AutoModel
    N = Nets.__new__(Nets); N.t = torch; N.ms = {}; N.dino = AutoModel.from_pretrained('facebook/dinov2-small').cuda().half().eval(); C.EXTRA = N.dino_res; os.environ['B13_OUT'] = 'ride13_dino'
    R13.run(fd, ef, od, a, b); print('DINOv2 ms per echo and picture, median / p95:', round(float(np.median(N.ms['dino'])), 1), round(float(np.percentile(N.ms['dino'], 95)), 1))


if __name__ == '__main__':
    if sys.argv[1] == 'dino': run_dino(sys.argv[2], sys.argv[3], sys.argv[4], *[int(x) for x in sys.argv[5:7]])
    elif sys.argv[1] == 'run': run(sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5], *[int(x) for x in sys.argv[6:8]])
    else: table(sys.argv[2], sys.argv[3], *sys.argv[4:5])
