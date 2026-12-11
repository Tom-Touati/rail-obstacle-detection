"""v25: second camera pass on x4 upsampled far crops, cued by radar tracks, with evidence from several aligned past crops.
Switches (environment, 0 / 1, both default 0 = v16 exactly): V25_CROP (the pass itself), V25_STACK (use the past crops too; 0 = the newest crop only).
Constants and the evidence table: far25.json (eval/v25_make_table.py; fitted on the DEV half of the FAR set only). Protocol: eval/out/v25_prereg.md + v25_amendments.md.
Causal: only frames received so far; the crop position comes from the radar track, the INS and the rail band of each frame."""
import json
import math
import os
from collections import deque

import cv2
import numpy as np

import align25 as A25
import params as P

HERE = os.path.dirname(os.path.abspath(__file__))
N9 = os.environ.get('N9_SIZE', '1') == '1'         # one body, two echoes: the body goes to the echo it fits by foot row AND size (0 = v25: foot row only)
CROP, STACK = os.environ.get('V25_CROP', '0') == '1', os.environ.get('V25_STACK', '0') == '1'
N, SC, FX, FY = 96, 4, 48, 70                     # crop in source px, upsampling, foot point in the crop
Z_MIN, Z_MAX, MAX_TRACKS = 200.0, 700.0, 4
SIZE_W = 2.0                                      # weight of the size misfit, as in the whole-frame matching (perception.py)
HK = P.F_PX * P.PERSON_H_M
shift = lambda x, y: np.array([[1, 0, x], [0, 1, y], [0, 0, 1]], float)
H3 = lambda M: np.vstack([M, [0, 0, 1]])


def boxmean(m, hp):
    """mean over the person box (0.35 hp x 0.9 hp) standing on each pixel"""
    w, h = max(1, int(round(.35 * hp)) | 1), max(2, int(round(.9 * hp)))
    return cv2.boxFilter(m.astype(np.float32), -1, (w, h), anchor=(w // 2, h - 1), borderType=cv2.BORDER_REPLICATE)


def gate(Z, row_tol):
    tv, tu = row_tol(Z), P.CORRIDOR_HALF_M * P.F_PX / Z
    return (slice(int(max(0, round(FY - tv))), int(min(N - 1, round(FY + tv))) + 1), slice(int(max(0, round(FX - tu))), int(min(N - 1, round(FX + tu))) + 1))


def body_height(m, x, y, hp):
    """height (source px) of the body in the probability map: rows around (x, y) where the mean over the body width stays above half of its maximum"""
    w = max(1, int(round(.35 * hp))) // 2; p = m[:, max(0, x - w):x + w + 1].mean(1); r = int(np.clip(round(y - .45 * hp), 0, N - 1)); lo = max(0, int(y - 2 * hp)); hi = min(N, int(y + .5 * hp) + 1)
    r = lo + int(np.argmax(p[lo:hi])); t = .5 * p[r]; a = b = r
    while a > 0 and p[a - 1] >= t:
        a -= 1
    while b < N - 1 and p[b + 1] >= t:
        b += 1
    return float(b - a + 1)


class CropNet:
    """Same Mask2Former as the whole-frame pass, on a batch of 384 x 384 crops -> person probability per source pixel (96 x 96)."""
    def __init__(self, seg):
        import torch
        from camera import MODEL, _person_lut
        self.t = torch; self.dev = 'cuda' if torch.cuda.is_available() else 'cpu'
        if hasattr(seg, 'model'):
            self.m, pr = seg.model, seg.proc
        else:                                     # development: the whole-frame pass reads a cache, the crops are live
            from transformers import AutoImageProcessor, Mask2FormerForUniversalSegmentation
            pr = AutoImageProcessor.from_pretrained(MODEL); self.m = Mask2FormerForUniversalSegmentation.from_pretrained(MODEL).to(self.dev).eval()
            self.m = self.m.half() if self.dev == 'cuda' else self.m
        f = lambda v: torch.tensor(v).view(1, 3, 1, 1).to(self.dev)
        self.mean, self.std, self.p = f(pr.image_mean), f(pr.image_std), torch.tensor(_person_lut.astype(np.float32)).to(self.dev)

    def __call__(self, bgr):
        t = self.t; x = t.from_numpy(np.stack(bgr)[:, :, :, ::-1].copy()).to(self.dev).permute(0, 3, 1, 2).float() / 255; x = (x - self.mean) / self.std
        with t.no_grad():
            o = self.m(pixel_values=x.half() if self.dev == 'cuda' else x); c = o.class_queries_logits.float().softmax(-1)[..., :-1]
            s = t.einsum('bqc,bqhw->bchw', c, o.masks_queries_logits.float().sigmoid()); s = s / s.sum(1, keepdim=True).clamp(min=1e-6)
            return t.einsum('bchw,c->bhw', s, self.p[:s.shape[1]]).cpu().numpy()


class FarCrop:
    def __init__(self, seg):
        self.T = json.load(open(os.path.join(HERE, 'far25.json'), encoding='utf-8')); self.net = CropNet(seg); self.head = deque(maxlen=400); self.past = deque(maxlen=self.T['frames']); self.stats = dict(frames=0, crops=0, cpu=0.0, gpu=0.0)
        if os.environ.get('V25_COST_FILE'):
            import atexit
            atexit.register(lambda: json.dump(self.stats, open(os.environ['V25_COST_FILE'], 'w')))

    def on_ins(self, s):
        h = math.radians(float(s['heading_deg'])); h += 2 * math.pi * round((self.head[-1][1] - h) / (2 * math.pi)) if self.head else 0.0
        self.head.append((int(s['time_ms']), h))

    def heading(self, t):
        return float(np.interp(t, [a for a, _ in self.head], [b for _, b in self.head])) if self.head else 0.0

    def __call__(self, image, view, objs, odo, t_exp, persons, shadow=None, bodies=None, pre=None):
        """-> {track id: dict(score, term, n)} for confirmed tracks 200-700 m from the camera. term = log-odds to add (0 if below the threshold)."""
        import time
        t0 = time.perf_counter(); near = sorted((o for o in objs if o['confirmed'] and Z_MIN <= o['z_cam'] <= Z_MAX), key=lambda o: o['z_cam'])[:MAX_TRACKS]; out = {}; self.stats['frames'] += 1
        if not near:
            self.past.clear(); return out
        rec = dict(odo=odo, yaw=self.heading(t_exp), gray=None, pts=None, maps={}, rot=None)
        if STACK and pre is not None:             # N27 has aligned this frame already
            rec.update(pre)
            if self.past and rec['rot'] is None:
                self.past.clear()
        elif STACK:
            rec['gray'] = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY); rec['pts'] = A25.detect(rec['gray'])
            if self.past:                         # rotation previous frame -> this frame
                p, q = A25.track(rec['gray'], self.past[-1]['gray'], rec['pts']); r = A25.rotation(p, q, A25.foe(rec['yaw'] - self.past[-1]['yaw'])); rec['rot'] = None if r is None else r[0]
                if rec['rot'] is None:
                    self.past.clear()             # alignment lost: start again rather than add misplaced frames
        crops = []
        for o in near:
            v = view.row_of(o['z_cam']); f = (view.centre_at(v)[0], v); M = np.array([[SC, 0, SC * (FX - f[0]) + (SC - 1) / 2], [0, SC, SC * (FY - f[1]) + (SC - 1) / 2]], float)
            crops.append(cv2.warpAffine(image, M, (N * SC, N * SC), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)); rec['maps'][o['tid']] = [f, None]
        t1 = time.perf_counter()
        for o, m in zip(near, self.net(crops)):
            rec['maps'][o['tid']][1] = m
        t2 = time.perf_counter(); self.past.append(rec)
        for o in near:
            out[o['tid']] = self.evidence(o['tid'], o['z_cam'], view)
        self.stats['crops'] += len(near); self.stats['gpu'] += t2 - t1; self.stats['cpu'] += time.perf_counter() - t0 - (t2 - t1)
        if shadow is not None:
            shadow.crop(out, objs, self.same_place)           # N1
        if bodies is not None:                    # N27: an echo takes credit only from a body whose remembered place fits it
            bodies.crops(rec['maps'])
            for o in near:
                e = out[o['tid']]; b = bodies.body_at(e) if e['term'] > 0 else None
                if b is not None:
                    e['body'] = b.id
                    if not bodies.may(b, o, objs):
                        e['denied'] = e['term']; e['term'] = 0.0
                    else:
                        b.term[o['tid']] = e['term']
                elif e['term'] <= 0:              # nothing seen now: the echo keeps the fading credit of its own remembered body
                    b = bodies.own(o, objs)
                    if b is not None and b.age > 0 and o['tid'] in b.term:
                        e.update(term=b.term[o['tid']] * .9 ** b.age, held=b.id, body=b.id, u=b.box['u'], v=b.foot, hp=b.hp)
        return self.exclusive(out, persons)

    def evidence(self, tid, Z, view):
        T = self.T['stack' if STACK else 'single']; hp = HK / Z; g = gate(Z, view.row_tol); cur = self.past[-1]; f0 = cur['maps'][tid][0]; chain = np.zeros(3); total, n, raw = 0, 0, 0
        for a in range(len(self.past) if STACK else 1):
            r = self.past[-1 - a]
            if a:
                nw = self.past[-a]['rot']; chain = nw if a == 1 else A25.compose(chain, nw)
            if tid not in r['maps']:
                continue
            f, m = r['maps'][tid]
            if a:
                K = H3(A25.plane_matrix(chain, (Z + cur['odo'] - r['odo']) / Z, A25.foe(cur['yaw'] - r['yaw']))); R = shift(FX - f0[0], FY - f0[1]) @ K @ shift(f[0] - FX, f[1] - FY)
                m = cv2.warpAffine(m, R[:2], (N, N), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
            b = boxmean(m, hp)[g]; total = total + b; raw = raw + m; n += 1
        total = total / n; s = float(np.max(total)); y, x = np.unravel_index(int(np.argmax(total)), total.shape); dv, du = y + g[0].start - FY, x + g[1].start - FX
        k = next((i for i, hi in enumerate(T['bin_hi']) if Z < hi), len(T['bin_hi']) - 1)
        height = body_height(raw / n, x + g[1].start, y + g[0].start, hp)
        return dict(height=height, size=abs(math.log(height / hp)), score=s, n=n, term=T['term'][k] if s > T['threshold'] else 0.0, u=float(f0[0] + du), v=float(f0[1] + dv), hp=hp, misfit=abs(dv) / view.row_tol(Z))

    @staticmethod
    def same_place(a, b):
        """two person boxes (foot u, v, height hp) that are one person in the image"""
        lo, hi = min(a['hp'], b['hp']), max(a['hp'], b['hp'])
        return abs(a['u'] - b['u']) < 0.35 * hi and min(a['v'], b['v']) - max(a['v'] - a['hp'], b['v'] - b['hp']) > 0.5 * lo

    def exclusive(self, out, persons):
        """One person counts for one track (amendment A6). persons: {track id: whole-frame person blobs assigned to it}."""
        kept = []
        for tid, e in sorted(out.items(), key=lambda kv: kv[1]['misfit'] + (SIZE_W * kv[1]['size'] if N9 else 0.0)):
            if e['term'] <= 0:
                continue
            if any(self.same_place(e, k) or 'body' in e and e['body'] == k.get('body') for k in kept) or any(self.same_place(e, dict(u=b['u'], v=b['v'], hp=b['h'])) for t, bs in persons.items() if t != tid for b in bs):
                e['term'] = 0.0
            else:
                kept.append(e)
        return out
