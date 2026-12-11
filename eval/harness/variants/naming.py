"""Steps 3-6: name every reported object with a pretrained CLIP (openai/clip-vit-base-patch16, MIT licence; no training).
  crop      square around where the row's object stands (foot row from its distance, column from its lateral offset or the track
            centre), 40 % padding around a 2 m tall object, the scene left in (no blackout); upscaled to 224 px
  RES       step 3: crop from a half-size frame (640 x 360, the resolution a fast detector would see); step 4: from the full frame
  AVG       step 5: per object, the size-weighted mean of its embeddings so far; small things (< 40 px) are first aligned (ECC,
            translation) and averaged over their last 3 crops
  TRACK     step 6: per object the summed log-probabilities; a name only if it leads by MARGIN over the runner-up and its
            mean probability is at least TAU, otherwise 'unknown obstacle'; a row is never dropped
Text: 'a photo of a {} on a railway track' for the 14 classes, plus background prompts. Text and image embeddings are cached."""
import hashlib, json, os, time

import cv2
import numpy as np

CLASSES = {'person': 'person', 'pole': 'metal pole', 'tripod': 'surveying tripod', 'drum': 'barrel', 'barrier': 'construction barrier', 'block': 'concrete block',
           'beam': 'wooden beam', 'box': 'cardboard box', 'rock': 'rock', 'branch': 'tree branch', 'bicycle': 'bicycle', 'wheelchair': 'wheelchair',
           'ladder': 'ladder', 'gate': 'gate'}
BACK = ['an empty railway track', 'a shadow on railway tracks', 'a railway switch', 'gravel between rails']
MODEL = 'openai/clip-vit-base-patch16'
vec = lambda x: x if hasattr(x, 'norm') else getattr(x, 'text_embeds', None) if getattr(x, 'text_embeds', None) is not None else getattr(x, 'image_embeds', None) if getattr(x, 'image_embeds', None) is not None else x.pooler_output   # transformers 4 returns the tensor, 5 an output object


class Namer:
    def __init__(self, res=0.5, avg=False, track=False, tau=0.5, margin=1.0, cache=None, extra_bg=()):
        import torch
        from transformers import CLIPModel, CLIPProcessor
        torch.set_num_threads(int(os.environ.get('NAMER_THREADS', '1'))); self.t = torch
        self.dev = 'cuda' if torch.cuda.is_available() else 'cpu'; self.m = CLIPModel.from_pretrained(MODEL).to(self.dev).eval(); self.proc = CLIPProcessor.from_pretrained(MODEL)
        bg = BACK + list(extra_bg); names = list(CLASSES) + ['_bg%d' % i for i in range(len(bg))]; self.names = names
        txt = [f'a photo of a {CLASSES[n]} on a railway track' for n in CLASSES] + [f'a photo of {b}' for b in bg]
        with torch.no_grad():
            e = self.m.get_text_features(**self.proc(text=txt, return_tensors='pt', padding=True).to(self.dev)); self.T = torch.nn.functional.normalize(vec(e), dim=-1).cpu().numpy()
        self.res, self.avg, self.track, self.tau, self.margin, self.cache = res, avg, track, tau, margin, cache; self.mem = {}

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
            x = self.proc(images=[np.ascontiguousarray(c[:, :, ::-1]) for c in crops], return_tensors='pt').to(self.dev); e = self.m.get_image_features(**x)
        return self.t.nn.functional.normalize(vec(e), dim=-1).cpu().numpy()

    def stack(self, crops):
        """ECC translation alignment of the last crops onto the newest, then their mean (small rigid things only)"""
        ref = cv2.cvtColor(crops[-1], cv2.COLOR_BGR2GRAY).astype(np.float32); out = [crops[-1].astype(np.float32)]
        for c in crops[:-1]:
            W = np.eye(2, 3, dtype=np.float32)
            try:
                _, W = cv2.findTransformECC(ref, cv2.cvtColor(c, cv2.COLOR_BGR2GRAY).astype(np.float32), W, cv2.MOTION_TRANSLATION, (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 30, 1e-4), None, 3)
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


def attach(V, **kw):
    kw = dict(kw); kw.pop('name', None)
    """V = a running v29 variant: after each picture, name its rows"""
    from common import DATA
    V.needs_image = True; V.namer = Namer(cache=os.path.join(DATA, 'cache', 'embeddings'), **kw); frame0 = V.frame

    def frame(f):
        rows, ms = frame0(f); t = time.perf_counter(); p = V.p; P = V.P; img = f['image']; ax = getattr(getattr(p, 'blob', None), 'ax', None)
        vh = ax.v_h if ax is not None else P.V_H; spd = p.ego.speed() if p.ego.ready() else 0.0
        for r in rows:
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
