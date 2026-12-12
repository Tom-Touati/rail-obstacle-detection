"""Steps 3-6: name every reported object with a pretrained CLIP (openai/clip-vit-base-patch16, MIT licence; no training).
  crop      square around where the row's object stands (foot row from its distance, column from its lateral offset or the track
            centre), 40 % padding around a 2 m tall object, the scene left in (no blackout); upscaled to 224 px
  RES       step 3: crop from a half-size frame (640 x 360, the resolution a fast detector would see); step 4: from the full frame
  AVG       step 5: per object, the size-weighted mean of its embeddings so far; small things (< 40 px) are first aligned (ECC,
            translation) and averaged over their last 3 crops
  TRACK     step 6: per object the summed log-probabilities; a name only if it leads by MARGIN over the runner-up and its
            mean probability is at least TAU, otherwise 'unknown obstacle'; a row is never dropped
Text: 'a photo of a {} on a railway track' for the 14 classes, plus background prompts. Text and image embeddings are cached."""
import collections, hashlib, json, os, time

import cv2
import numpy as np

CLASSES = {'person': 'person', 'pole': 'metal pole', 'tripod': 'surveying tripod', 'drum': 'barrel', 'barrier': 'construction barrier', 'block': 'concrete block',
           'beam': 'wooden beam', 'box': 'cardboard box', 'rock': 'rock', 'branch': 'tree branch', 'bicycle': 'bicycle', 'wheelchair': 'wheelchair',
           'ladder': 'ladder', 'gate': 'gate'}
BACK = ['an empty railway track', 'a shadow on railway tracks', 'a railway switch', 'gravel between rails']
MODEL = 'openai/clip-vit-base-patch16'
BINS = [(4, 8), (8, 12), (12, 20), (20, 40), (40, 80), (80, 1e9)]       # pixels per metre at the object's distance (step 7 calibration bins)
S_MEM = [6, 10, 16, 30, 60, 100]                                           # where the clear-track memory samples each bin
sbin = lambda s: next((i for i, (a, b) in enumerate(BINS) if a <= s < b), 0 if s < 4 else len(BINS) - 1)
vec = lambda x: x if hasattr(x, 'norm') else getattr(x, 'text_embeds', None) if getattr(x, 'text_embeds', None) is not None else getattr(x, 'image_embeds', None) if getattr(x, 'image_embeds', None) is not None else x.pooler_output   # transformers 4 returns the tensor, 5 an output object


def ellipse(k, s):
    """step 7.2 highlight, in crop pixels (k = crop pixels per frame pixel, s = frame pixels per metre at the object's distance): a thing
    1.8 m tall and 1.8 m wide standing on the foot point; the crop (Namer.box) is centred 1 m above the foot point"""
    side = 224 / k; cy = (side / 2 + s - 0.9 * s) * k; return (112, int(round(cy))), (max(6, int(round(0.9 * s * k))), max(6, int(round(1.0 * s * k))))


def styled(c, k, s, style):
    """plain = today's crop; ell = thin red ellipse; blur = outside the ellipse blurred, inside sharp; both"""
    if style == 'plain': return c
    (cx, cy), (ax, ay) = ellipse(k, s); out = c
    if style in ('blur', 'both'):
        m = np.zeros((224, 224), np.float32); cv2.ellipse(m, (cx, cy), (ax, ay), 0, 0, 360, 1.0, -1); m = cv2.GaussianBlur(m, (0, 0), 4)[..., None]
        out = (c * m + cv2.GaussianBlur(c, (0, 0), 5) * (1 - m)).astype(np.uint8)
    if style in ('ell', 'both'):
        out = out.copy(); cv2.ellipse(out, (cx, cy), (ax, ay), 0, 0, 360, (0, 0, 255), 2, cv2.LINE_AA)
    return out


class Namer:
    def __init__(self, res=0.5, avg=False, track=False, tau=0.5, margin=1.0, cache=None, extra_bg=(), every=1, fast=False, narrow_forks=False,
                 style='plain', min_px=8, early_tau=0.8, cmem=None, u_thr=None, mem_n=40, side_n=3):
        import torch
        from transformers import CLIPModel, CLIPProcessor
        torch.set_num_threads(int(os.environ.get('NAMER_THREADS', '1'))); self.t = torch
        self.dev = 'cuda' if torch.cuda.is_available() else 'cpu'; self.m = CLIPModel.from_pretrained(MODEL).to(self.dev).eval(); self.proc = CLIPProcessor.from_pretrained(MODEL)
        bg = BACK + list(extra_bg); names = list(CLASSES) + ['_bg%d' % i for i in range(len(bg))]; self.names = names
        txt = [f'a photo of a {CLASSES[n]} on a railway track' for n in CLASSES] + [f'a photo of {b}' for b in bg]
        with torch.no_grad():
            e = self.m.get_text_features(**self.proc(text=txt, return_tensors='pt', padding=True).to(self.dev)); self.T = torch.nn.functional.normalize(vec(e), dim=-1).cpu().numpy()
        self.res, self.avg, self.track, self.tau, self.margin, self.cache = res, avg, track, tau, margin, cache; self.mem = {}
        self.every, self.fast, self.narrow_forks = every, fast, narrow_forks                                  # fast: one batched fp16 call per picture; a new embedding per object only every `every` pictures
        if fast and self.dev == 'cuda': self.m = self.m.half()
        # step 7: style = highlight of the crop (7.2); min_px / early_tau = averaging starts at min_px, a name below 8 px only if p >= early_tau (7.3);
        # cmem = clear-track memory (7.4): None, 'score' (unusual score only), 'gate' (residual named only when unusual), 'gate_sw' (+ side-rail memory)
        self.style, self.min_px, self.early_tau, self.cmem, self.u_thr = style, min_px, early_tau, cmem, u_thr or {}
        self.cm = {b: collections.deque(maxlen=mem_n) for b in range(len(BINS))}; self.sm = {b: collections.deque(maxlen=side_n) for b in range(len(BINS))}
        self.ncls = len(CLASSES)

    def box(self, u, v, z, f_px):
        h = f_px * 2.0 / max(z, 1.0); side = max(24.0, 1.4 * h); return u - side / 2, v - 0.5 * h - side / 2, side

    def embed(self, img, key, box):
        k = hashlib.md5(f'{MODEL}|{key}|{self.res}|{[round(x, 1) for x in box]}'.encode()).hexdigest()
        p = self.cache and os.path.join(self.cache, k[:2], k + '.npy')
        if p and os.path.exists(p): return np.load(p)
        crop = self.cut(img, box); e = self.encode([crop])[0]
        if p: os.makedirs(os.path.dirname(p), exist_ok=True); np.save(p, e)
        return e

    def cut(self, img, box):
        x0, y0, s = box; im = img if self.res == 1 else cv2.resize(img, None, fx=self.res, fy=self.res, interpolation=cv2.INTER_AREA); r = self.res
        M = np.float32([[224 / (s * r), 0, -x0 * r * 224 / (s * r)], [0, 224 / (s * r), -y0 * r * 224 / (s * r)]])
        return cv2.warpAffine(im, M, (224, 224), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)

    def encode(self, crops):
        with self.t.no_grad():
            if self.fast:                                  # crops are 224 x 224 already: normalise on the device, no processor round trip
                n0 = len(crops); crops = list(crops) + [crops[0]] * (-n0 % 4)            # batch padded to a multiple of 4: few shapes, no new kernel choice in the run
                x = self.t.from_numpy(np.ascontiguousarray(np.stack(crops)[..., ::-1])).to(self.dev).permute(0, 3, 1, 2).float() / 255.0
                m, sd = (self.t.tensor(v, device=self.dev).view(1, 3, 1, 1) for v in (self.proc.image_processor.image_mean, self.proc.image_processor.image_std))
                x = (x - m) / sd; e = vec(self.m.get_image_features(pixel_values=x.half() if self.dev == 'cuda' else x))[:n0]
            else:
                x = self.proc(images=[np.ascontiguousarray(c[:, :, ::-1]) for c in crops], return_tensors='pt').to(self.dev); e = self.m.get_image_features(**x)
        return self.t.nn.functional.normalize(vec(e).float(), dim=-1).cpu().numpy()

    def stack(self, crops):
        """ECC translation alignment of the last crops onto the newest, then their mean (small rigid things only). The crops of small things are
        upscaled, so the alignment is found at 64 x 64 and scaled up (same result, 12 times less work)"""
        g = lambda c: cv2.resize(cv2.cvtColor(c, cv2.COLOR_BGR2GRAY), (64, 64), interpolation=cv2.INTER_AREA).astype(np.float32)
        ref = g(crops[-1]); out = [crops[-1].astype(np.float32)]
        for c in crops[:-1]:
            W = np.eye(2, 3, dtype=np.float32)
            try:
                _, W = cv2.findTransformECC(ref, g(c), W, cv2.MOTION_TRANSLATION, (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 30, 1e-4), None, 3)
                W[:, 2] *= 224 / 64.0
                out.append(cv2.warpAffine(c, W, (224, 224), flags=cv2.INTER_LINEAR + cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE).astype(np.float32))
            except cv2.error: pass
        return np.clip(np.mean(out, 0), 0, 255).astype(np.uint8)

    def name(self, rid, img, key, box, size_px):
        """-> (class or None, probabilities)"""
        st = self.mem.setdefault(rid, dict(e=None, w=0.0, lp=np.zeros(len(self.names)), n=0, crops=[]))
        if self.avg and size_px < 40:
            st['crops'] = (st['crops'] + [self.cut(img, box)])[-3:]; e = self.encode([self.stack(st['crops'])])[0] if len(st['crops']) > 1 else self.embed(img, key, box)
        else: e = self.embed(img, key, box)
        if self.avg:
            w = max(size_px, 1.0); st['e'] = e * w if st['e'] is None else st['e'] + e * w; st['w'] += w; e = st['e'] / np.linalg.norm(st['e'])
        p = np.exp(100 * self.T @ e); p /= p.sum(); st['lp'] += np.log(p + 1e-9); st['n'] += 1
        if self.track:
            q = st['lp'] / st['n']; o = np.argsort(-st['lp']); top, second = o[0], o[1]
            ok = st['lp'][top] - st['lp'][second] >= self.margin and np.exp(q[top]) >= self.tau and not self.names[top].startswith('_')
            return (self.names[top] if ok else 'unknown obstacle'), p
        k = int(np.argmax(p)); return (self.names[k] if p[k] >= self.tau and not self.names[k].startswith('_') else None), p


    def memory(self, b):
        """clear-track memory of size bin b: median of its last crops (unit vector), or None; side-rail memory: mean of the last few"""
        m = self.cm[b]; sm = self.sm[b]
        cm = (lambda x: x / np.linalg.norm(x))(np.median(np.stack(m), 0)) if len(m) >= 5 else None
        return cm, ((lambda x: x / np.linalg.norm(x))(np.mean(np.stack(sm), 0)) if len(sm) >= 1 else None)

    def name_many(self, items, extra=()):
        """fast path: items = [(rid, img, key, box, size_px)] of one picture -> [class or None]; one batched model call.
        extra = [(kind 'clear' | 'side', img, box, size)]: memory crops of the same picture, in the same call"""
        todo, crops, out = [], [], []
        for rid, img, key, box, size in items:
            st = self.mem.setdefault(rid, dict(e=None, w=0.0, lp=np.zeros(len(self.names)), n=0, crops=[], seen=0, p=None)); st['seen'] += 1
            if st['e'] is not None and (st['seen'] + hash(rid)) % self.every: continue     # staggered: objects take turns, so few embed in the same picture
            c = self.cut(img, box)
            if self.avg and size < 40:
                st['crops'] = (st['crops'] + [c])[-3:]; c = self.stack(st['crops']) if len(st['crops']) > 1 else c
            todo.append((st, size)); crops.append(styled(c, 224.0 / box[2], size, self.style))
        for kind, img, box, size in extra: crops.append(styled(self.cut(img, box), 224.0 / box[2], size, self.style))
        E = self.encode(crops) if crops else []
        for (kind, img, box, size), e in zip(extra, E[len(todo):]): (self.cm if kind == 'clear' else self.sm)[sbin(size)].append(e)
        for (st, size), e in zip(todo, E[:len(todo)]):
            w = max(size, 1.0) if self.avg else 1.0; st['e'] = e * w if (st['e'] is None or not self.avg) else st['e'] + e * w; st['w'] += w
            a = st['e'] / np.linalg.norm(st['e']); p = np.exp(100 * self.T @ a); st['p'] = p / p.sum(); st['lp'] += np.log(st['p'] + 1e-9); st['n'] += 1
        for rid, img, key, box, size in items:
            st = self.mem[rid]; p = st['p']; a = st['e'] / np.linalg.norm(st['e']); isbg = np.arange(len(self.names)) >= self.ncls
            st['o'] = float(np.log(p[~isbg].sum() + 1e-9) - np.log(p[isbg].sum() + 1e-9)); st['size'] = size; st['u'] = None
            if self.cmem:
                b = sbin(size); m, ms = self.memory(b)
                if m is not None:
                    st['u'] = 1.0 - float(a @ m)
                    if self.cmem in ('gate', 'gate_sw'):
                        if st['u'] < self.u_thr.get(str(b), self.u_thr.get(b, 1.0)): out.append(None); continue        # like clear track: no name
                        r = a - (a @ m) * m
                        if self.cmem == 'gate_sw' and ms is not None:
                            b2 = ms - (ms @ m) * m; b2 /= max(np.linalg.norm(b2), 1e-6); r = r - (r @ b2) * b2
                        q = np.exp(100 * self.T[:self.ncls] @ (r / np.linalg.norm(r))); q /= q.sum(); k = int(np.argmax(q))
                        out.append(self.names[k] if q[k] >= self.tau and (size >= 8 or q[k] >= self.early_tau) else None); continue
            if self.track:
                q = st['lp'] / st['n']; o = np.argsort(-st['lp']); ok = st['lp'][o[0]] - st['lp'][o[1]] >= self.margin and np.exp(q[o[0]]) >= self.tau and not self.names[o[0]].startswith('_')
                out.append(self.names[o[0]] if ok else 'unknown obstacle'); continue
            k = int(np.argmax(p)); out.append(self.names[k] if p[k] >= self.tau and not self.names[k].startswith('_') and (size >= 8 or p[k] >= self.early_tau) else None)
        return out


def attach(V, **kw):
    kw = dict(kw); kw.pop('name', None)
    """V = a running v29 variant: after each picture, name its rows"""
    from common import DATA
    V.needs_image = True; V.namer = Namer(cache=os.path.join(DATA, 'cache', 'embeddings'), **kw); frame0 = V.frame

    def frame(f):
        rows, ms = frame0(f); t = time.perf_counter(); p = V.p; P = V.P; img = f['image']; ax = getattr(getattr(p, 'blob', None), 'ax', None)
        vh = ax.v_h if ax is not None else P.V_H; spd = p.ego.speed() if p.ego.ready() else 0.0
        if V.namer.fast:
            items, rr = [], []
            for r in rows:
                r.pop('_fork', None)
                if r['class'] == 'person': continue
                z = r['range_m'] + spd * P.FRAME_LATENCY_MS / 1000.0; v = vh + P.F_FOOT / max(z, 1.0)
                u = (ax.u[int(np.clip(v, 0, ax.H - 1))] if ax is not None else P.U_VP) + P.F_PX * float(r.get('lateral_m') or 0.0) / max(z, 1.0)
                if P.F_PX / max(z, 1.0) < V.namer.min_px: continue                       # below 8 px for a 1 m thing there is nothing to name (step 7.3: averaging from min_px)
                box = V.namer.box(u, v, z, P.F_PX)
                if V.namer.narrow_forks and getattr(V, 'fork_cells', None):         # step 6: in a fork zone the crop is only as wide as our track
                    from variants import forks as FK
                    now = p.ego.odo_at(f['time_ms']); s_ = now + r['range_m']
                    if any(c * FK.CELL - FK.NEAR <= s_ <= c * FK.CELL + FK.CELL + FK.NEAR for c, n in V.fork_cells.items() if n >= FK.NEED):
                        sd = max(24.0, 1.3 * P.RAIL_BAND_W * P.F_PX / max(z, 1.0)); box = (u - sd / 2, v - 0.8 * sd, sd)
                items.append((r['id'], img, f.get('key'), box, P.F_PX / max(z, 1.0))); rr.append(r)
            extra = []
            if V.namer.cmem and ax is not None:                                          # step 7.4: one clear-track crop and one side crop per picture, size bins in turn
                V._mi = getattr(V, '_mi', -1) + 1; b = V._mi % len(S_MEM); s_ = S_MEM[b]; z = P.F_PX / s_; v = vh + P.F_FOOT / z
                if v < ax.H - 2 and not any(abs(r['range_m'] - z) < max(15.0, 0.1 * z) for r in rows):
                    u = float(ax.u[int(v)]); extra.append(('clear', img, V.namer.box(u, v, z, P.F_PX), float(s_)))
                    sg = 1 if (V._mi // len(S_MEM)) % 2 else -1; extra.append(('side', img, V.namer.box(u + sg * 2.0 * s_, v, z, P.F_PX), float(s_)))
            for r, c in zip(rr, V.namer.name_many(items, extra)):
                if c is not None: r['class'] = c
                elif V.namer.track: r['class'] = 'unknown obstacle'
            rows_done = True
        else: rows_done = False
        for r in ([] if rows_done else rows):
            fork = r.pop('_fork', False)
            if r['class'] == 'person': continue                                          # v29's person stays a person
            z = r['range_m'] + spd * P.FRAME_LATENCY_MS / 1000.0; v = vh + P.F_FOOT / max(z, 1.0)
            u = (ax.u[int(np.clip(v, 0, ax.H - 1))] if ax is not None else P.U_VP) + P.F_PX * float(r.get('lateral_m') or 0.0) / max(z, 1.0)
            b = V.namer.box(u, v, z, P.F_PX); size = P.F_PX * 1.0 / max(z, 1.0); c, _ = V.namer.name(r['id'], img, f'{f.get("key")}', b, size)
            if fork and c in (None, 'unknown obstacle'): r['class'] = 'infrastructure'; r['confidence'] = min(r['confidence'], 0.29); continue   # 2+3: in a fork only a named thing alarms
            if c is not None: r['class'] = c
            elif V.namer.track: r['class'] = 'unknown obstacle'
        ms['naming'] = round(1e3 * (time.perf_counter() - t), 2); ms['total'] = round(ms['total'] + ms['naming'], 2); return rows, ms
    V.frame = frame
