"""Step 12 study: what each enhancement of the far crop (sr12.py) does to the segmenter's person score and to CLIP's person probability.
    HARNESS_SET=real python sr12_study.py ride OUT_DIR [METHOD...]     the ride: the near worker's crop per picture (380-960 m), and crops with no person
    python sr12_study.py ext OUT_DIR [METHOD...]                        RailGoerl24: REAL far persons (boxes 8-22 px tall in the 1280 x 720 picture) and person-free crops
    python sr12_study.py sim OUT_DIR [METHOD...]                        RailGoerl24: SIMULATED far bursts (near persons 64-90 px, blurred, shrunk to 10 / 14 / 20 px,
                                                                        9 pictures with random sub-pixel shake, noise, JPEG) for the multi-frame methods
    python sr12_study.py table OUT_DIR                                  the tables
Score = the far crop's own reading (crop25 / order9): the largest mean person probability over a person-sized box standing near the foot point;
'named' = above far25.json's threshold. Because an enhancement shifts the whole score distribution, every method is ALSO read at its own threshold
with the same false rate on that set's person-free crops as bilinear has at far25's threshold ('matched').
Person-free crops of the ride: 'clear' (our track 250 / 350 m ahead while the workers are beyond 900 m), 'side' (75 px left / right of the track at the
workers' row: trees, fence, vehicles), 'pole' (foot of a pole of the stored label mask, read as a 14 px person). The ride is development data.
RG / RGTRUTH as in bench_naming.py. Never reads evaluate.py; nothing is fitted."""
import collections, json, os, sys

import cv2
import numpy as np

from common import *
import sr12

ZLO, ZHI = 380.0, 960.0
PICS = (900, 750, 650, 550, 450)


def clip_cut(crop, Z, f_px):
    """the namer's box (naming.Namer.box) cut out of the enhanced 4 x crop"""
    h = f_px * 2.0 / max(Z, 1.0); side = max(24.0, 1.4 * h); k = 224 / (sr12.SC * side)
    x0, y0 = sr12.SC * (sr12.FX - side / 2) + 1.5, sr12.SC * (sr12.FY - 0.5 * h - side / 2) + 1.5
    return cv2.warpAffine(crop, np.float32([[k, 0, -x0 * k], [0, k, -y0 * k]]), (224, 224), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)


THINGS = [0, 1, 19, 20, 21, 22] + list(range(32, 63))          # Mapillary Vistas: animals, humans, objects (banner ... trash can, poles), vehicles; everything else is ground, structure, nature, sky


class FullNet:
    """crop25.CropNet's pass, returning two maps per crop: the person probability (as the pipeline reads it) and the probability of ANY thing class"""
    def __init__(self, cn): self.cn = cn

    def __call__(self, bgr):
        cn = self.cn; t = cn.t; x = t.from_numpy(np.stack(bgr)[:, :, :, ::-1].copy()).to(cn.dev).permute(0, 3, 1, 2).float() / 255; x = (x - cn.mean) / cn.std
        with t.no_grad():
            o = cn.m(pixel_values=x.half() if cn.dev == 'cuda' else x); c = o.class_queries_logits.float().softmax(-1)[..., :-1]
            s = t.einsum('bqc,bqhw->bchw', c, o.masks_queries_logits.float().sigmoid()); s = s / s.sum(1, keepdim=True).clamp(min=1e-6)
            return t.stack([t.einsum('bchw,c->bhw', s, cn.p[:s.shape[1]]), s[:, [k for k in THINGS if k < s.shape[1]]].sum(1)], 1).cpu().numpy()


class Bench:
    def __init__(self, methods, net, hk, f_px, namer=None):
        self.enh = {m: sr12.Enhancer(m) for m in methods}; self.net, self.hk, self.f, self.namer = net, hk, f_px, namer; self.rec = []; self.todo = []; self.pics = {}

    def add(self, tag, target, Z, hist, tv, tu, pic=None, cls='person'):
        for m, e in self.enh.items(): self.todo.append((tag, target, Z, m, e.crop(hist), tv, tu, pic, cls))
        if len(self.todo) >= 64: self.flush()

    def flush(self):
        if not self.todo: return
        crops = [t[4] for t in self.todo]; maps = np.concatenate([self.net(crops[i:i + 16]) for i in range(0, len(crops), 16)])
        maps = np.stack([self.enh[t[3]].back(mp, t[2]) for t, mp in zip(self.todo, maps)])
        if self.namer is not None:
            cl = [clip_cut(t[4], t[2], self.f) for t in self.todo]; E = np.concatenate([self.namer.encode(cl[i:i + 32]) for i in range(0, len(cl), 32)]); P = np.exp(100 * E @ self.namer.T.T); P /= P.sum(1, keepdims=True)
        for j, (tag, target, Z, m, crop, tv, tu, pic, cls) in enumerate(self.todo):
            mp = maps[j] if maps[j].ndim == 2 else maps[j][0]; s, y, x = sr12.score(mp, self.hk / Z, tv, tu); r = dict(tag=tag, target=target, Z=round(float(Z), 1), m=m, s=round(s, 5), y=y, x=x, cls=cls)
            if maps[j].ndim == 3: r['g'] = round(sr12.score(maps[j][1], self.hk / Z, tv, tu, wide=True)[0], 5)      # class-agnostic: the segmenter's 'thing' probability (FullNet)
            if self.namer is not None:
                nm = self.namer.names; r.update(pp=round(float(P[j, nm.index('person')]), 4), top=nm[int(np.argmax(P[j]))], ob=round(float(sum(P[j, i] for i, n in enumerate(nm) if not n.startswith('_'))), 4))
            self.rec.append(r)
            if pic: self.pics.setdefault(pic, {})[m] = (crop, mp.astype(np.float16), Z, s, y, x)
        self.todo = []

    def done(self, out, name):
        self.flush(); os.makedirs(out, exist_ok=True)
        save(os.path.join(out, name + '.json'), dict(rec=self.rec, ms={m: [round(float(np.median(e.ms)), 2), round(float(np.percentile(e.ms, 95)), 2), len(e.ms)] for m, e in self.enh.items() if e.ms}))
        for k, d in self.pics.items(): np.savez_compressed(os.path.join(out, f'pic_{name}_{k}.npz'), **{f'{m}__crop': v[0] for m, v in d.items()}, **{f'{m}__map': v[1] for m, v in d.items()}, **{f'{m}__meta': np.array(v[2:], float) for m, v in d.items()})


def ride(out, methods):
    import run as R
    from variants.base import read
    R.init('v29_s10bh'); V = R.VAR; import crop25 as C
    ctx = {}; orig = C.FarCrop.__call__

    def call(self, image, view, objs, odo, t_exp, persons):
        ctx.update(image=image, view=view, far=self, n=ctx.get('n', 0) + 1); return orig(self, image, view, objs, odo, t_exp, persons)
    C.FarCrop.__call__ = call
    pk = R.pkg('ride'); msg = R._msg['ride']; V.start(pk); k = 0; near = next(o for o in pk['objects'] if o['name'] == 'person_near'); trip = next(o for o in pk['objects'] if o['name'] == 'tripod'); hist = collections.deque(maxlen=9); B = None; done = set(); P = C.P; npole = 0
    foot = lambda vw, Z, du=0.0: ((lambda v: (vw.centre_at(v)[0] + du, v))(vw.row_of(Z)))
    for i, fr in enumerate(pk['frames']):
        while k < len(msg) and msg[k][0] <= fr['t']:
            (V.on_radar if msg[k][1] else V.on_ins)(msg[k][2]); k += 1
        f = read(fr, True, V.masks); n0 = ctx.get('n', 0); V.frame(f)
        if ctx.get('n', 0) == n0: hist.clear(); continue                         # no view in this picture
        if B is None: B = Bench(methods, FullNet(ctx['far'].net), C.HK, P.F_PX, getattr(V, 'namer', None))
        vw = ctx['view']; hist.append((ctx['image'], vw, fr['odo'])); Zn = near['s'] - fr['odo']; gate = lambda Z: (vw.row_tol(Z), P.CORRIDOR_HALF_M * P.F_PX / Z)
        H = lambda s_obj, du=0.0: [(im, foot(v_, s_obj - od, du), s_obj - od) for im, v_, od in hist]
        if ZLO <= Zn <= ZHI:
            pic = next((p for p in PICS if p not in done and Zn <= p), None); done.add(pic)
            B.add(i, 'near', Zn, H(near['s']), *gate(Zn), pic=pic and f'near{pic}')
            if i % 4 == 0:
                for du in (-75.0, 75.0): B.add(i, 'side', Zn, H(near['s'], du), *gate(Zn), cls=None)
        Zt = trip['s'] - fr['odo']
        if 200 <= Zt <= 700 and i % 4 == 0: B.add(i, 'tripod', Zt, H(trip['s']), *gate(Zt), cls='tripod', pic='tripod450' if 'tr' not in done and Zt <= 450 and not done.add('tr') else None)
        if Zn > 900 and i % 4 == 0:
            for Zp in (250.0, 350.0): B.add(i, 'clear', Zp, H(fr['odo'] + Zp), *gate(Zp), cls=None)
        if i % 8 == 0 and f.get('labels') is not None and Zn > 60:
            lab = f['labels']; lab = lab if lab.shape[0] == 720 else cv2.resize(lab, (1280, 720), interpolation=cv2.INTER_NEAREST); pm = np.isin(lab, (45, 47)).astype(np.uint8)
            nc, _, st, _ = cv2.connectedComponentsWithStats(pm, 8); c = [s for s in st[1:] if s[3] >= 14 and s[2] <= 10 and 300 <= s[1] + s[3] <= 640 and 60 < s[0] < 1220]
            for s in sorted(c, key=lambda s: -s[3])[:2]:
                fp = (s[0] + s[2] / 2.0, float(s[1] + s[3])); Zp = C.HK / 14.0; npole += 1
                B.add(i, 'pole', Zp, [(im, fp, Zp) for im, _, _ in hist], *gate(Zp), pic=f'pole{npole}' if npole in (5, 20, 40) else None, cls='pole')
        if i % 50 == 0: print(i, round(Zn), len(B.rec), flush=True)
    B.done(out, 'ride')


def crop_net():
    sys.path.insert(0, os.path.join(REPO, 'solution_v26')); os.environ.setdefault('PERCEPTION_SEG', 'none')
    import crop25 as C
    return FullNet(C.CropNet(None)), C


def rg_sets():
    T = load(os.environ['RGTRUTH']); RG = os.environ['RG']; T = [t for t in T if os.path.exists(os.path.join(RG, t['stem'] + '.jpg'))]; by = collections.defaultdict(list)
    for t in T: by[t['stem'][:2]].append(t)
    def img(stem):
        im = cv2.imread(os.path.join(RG, stem + '.jpg')); return im if im.shape[1] == 1280 else cv2.resize(im, (1280, 720), interpolation=cv2.INTER_AREA)
    def free(t, fp, h):
        """a picture of the same recording with no person box near this place (nearest in time)"""
        c = [u for u in by[t['stem'][:2]] if not any(abs((b['box'][0] + b['box'][2]) / 2 - fp[0]) < 60 + 2 * h and abs(b['box'][3] - fp[1]) < 60 + 2 * h for b in u['boxes'])]
        return min(c, key=lambda u: abs(int(u['stem'][3:]) - int(t['stem'][3:]))) if c else None
    return T, img, free


def ext(out, methods):
    net, C = crop_net(); T, img, free = rg_sets(); rng = np.random.RandomState(12); pos = []
    for t in T:
        for b in t['boxes']:
            h = b['box'][3] - b['box'][1]
            if b['cls'] == 'person' and not b.get('truncated') and 8 <= h <= 22 and (b['box'][2] - b['box'][0]) < h: pos.append((t, b['box'], h))      # upright persons only
    sel = []
    for lo, hi in ((8, 12), (12, 16), (16, 22)):
        c = [p for p in pos if lo <= p[2] < hi or (hi == 22 and p[2] == 22)]; idx = rng.permutation(len(c))[:200]; sel += [c[j] for j in idx]
    namer = None
    try:
        sys.path.insert(0, HERE); from variants.naming import Namer; namer = Namer(res=1.0, fast=True)
    except Exception as e: print('no CLIP:', e)
    B = Bench(methods, net, C.HK, C.P.F_PX, namer); npic = collections.Counter()
    for j, (t, box, h) in enumerate(sel):
        fp = ((box[0] + box[2]) / 2.0, float(box[3])); Z = C.HK / h; bn = '8-12' if h < 12 else '12-16' if h < 16 else '16-22'; npic[bn] += 1
        B.add(t['stem'], 'person ' + bn, Z, [(img(t['stem']), fp, Z)], 3.0, 3.0, pic=f'person{bn}_{npic[bn]}' if npic[bn] in (3, 30) else None)
        u = free(t, fp, h)
        if u is not None: B.add(u['stem'], 'free ' + bn, Z, [(img(u['stem']), fp, Z)], 3.0, 3.0, pic=f'free{bn}_{npic[bn]}' if npic[bn] in (3,) else None)
        if j % 100 == 0: print(j, len(B.rec), flush=True)
    B.done(out, 'ext')


def things():
    """non-person objects of RailGoerl24 (hand boxes of eval/labels/v26_rg_objects.json, bicycle boxes of the data set) and OSDaR23 (boxes2d): [(image path, box, class)]"""
    KIND = {'box on rail': 'box', 'branch': 'branch', 'wheelchair': 'wheelchair', 'ladder': 'ladder'}; RG = os.environ['RG']; out = []; rng = np.random.RandomState(5)
    for o in load(os.path.join(REPO, 'eval/labels/v26_rg_objects.json'))['objects']:
        if o['kind'] in KIND and o['boxes'] != 'truth': out.append((f"{RG}/{o['rec']:02d}_{o['f']:08d}.jpg", o['boxes'][0], KIND[o['kind']]))
    bi = [(f"{RG}/{t['stem']}.jpg", b['box'], 'bicycle') for t in load(os.environ['RGTRUTH']) for b in t['boxes'] if b['cls'] == 'bicycle' and not b.get('truncated')]
    od = collections.defaultdict(list)
    for d in sorted(__import__('glob').glob(os.path.join(os.environ['OSDAR'], '*', 'truth.json'))):
        for fr in load(d)['frames']:
            for b in fr['boxes2d']:
                if b['type'] != 'person' and not b.get('clipped') and b['box'][0] >= 0 and b['box'][2] <= 1280 and b['box'][3] <= 720: od[b['type']].append((f"{os.path.dirname(d)}/frames/{fr['frame']}", b['box'], {'signal_pole': 'pole', 'catenary_pole': 'pole'}.get(b['type'], b['type'])))
    size = lambda b: (lambda w, h: h if w <= 2 * h else (w * h) ** 0.5)(b[2] - b[0], b[3] - b[1])
    far = [x for x in bi + sum(od.values(), []) if 8 <= size(x[1]) <= 22]; nearb = [x for x in bi if size(x[1]) >= 40]; out += [nearb[j] for j in rng.permutation(len(nearb))[:16]]
    for k, v in sorted(od.items()):
        v = [x for x in v if 40 <= size(x[1]) <= 200]; out += [v[j] for j in rng.permutation(len(v))[:10]]
    return [x for x in out if os.path.exists(x[0])], [x for x in far if os.path.exists(x[0])], size


def sim(out, methods):
    net, C = crop_net(); T, img, free = rg_sets(); rng = np.random.RandomState(12); src = []
    for t in T:
        for b in t['boxes']:
            h = b['box'][3] - b['box'][1]
            if b['cls'] == 'person' and not b.get('truncated') and 64 <= h <= 90 and (b['box'][2] - b['box'][0]) < 0.6 * h: src.append((t, b['box'], h))
    by = collections.defaultdict(list)
    for s in src: by[s[0]['stem'][:2]].append(s)
    sel = []
    for k, v in sorted(by.items()): sel += [v[j] for j in rng.permutation(len(v))[:4]]                      # at most 4 per recording
    sel = [sel[j] for j in rng.permutation(len(sel))[:60]]; c = np.array([80.0, 100.0]); npic = collections.Counter(); SIZES = (10, 16)
    sys.path.insert(0, HERE); from variants.naming import Namer; B = Bench(methods, net, C.HK, C.P.F_PX, Namer(res=1.0, fast=True))
    rd = lambda p: (lambda im: im if im.shape[1] == 1280 else cv2.resize(im, (1280, 720), interpolation=cv2.INTER_AREA))(cv2.imread(p))

    def burst(im, fp, s):
        bl = cv2.GaussianBlur(im, (0, 0), 0.8 * s); fr = []; d = rng.normal(0, 2.5, (9, 2)); d[-1] = 0; e = rng.normal(0, 1.0, (9, 2)); e[-1] = 0
        for k in range(9):
            M = np.array([[1 / s, 0, c[0] + d[k, 0] - fp[0] / s], [0, 1 / s, c[1] + d[k, 1] - fp[1] / s]]); x = cv2.warpAffine(bl, M, (160, 160), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101).astype(np.float32)
            x = np.clip(x + rng.normal(0, 2.0, x.shape), 0, 255).astype(np.uint8); x = cv2.imdecode(cv2.imencode('.jpg', x, [cv2.IMWRITE_JPEG_QUALITY, 90])[1], 1); fr.append((x, tuple(c + d[k] + e[k])))
        return fr
    for j, (t, box, h) in enumerate(sel):                                                                    # persons
        fp = ((box[0] + box[2]) / 2.0, float(box[3])); im = img(t['stem']); u = free(t, fp, h); imu = img(u['stem']) if u is not None else None
        for ht in SIZES:
            Z = C.HK / ht; npic['p', ht] += 1
            B.add(t['stem'], f'person {ht}', Z, [(x, f_, Z) for x, f_ in burst(im, fp, h / ht)], 3.0, 3.0, pic=f'person{ht}_{npic["p", ht]}' if npic['p', ht] in (4, 9) else None)
            if imu is not None: B.add(u['stem'], f'free {ht}', Z, [(x, f_, Z) for x, f_ in burst(imu, fp, h / ht)], 3.0, 3.0, cls=None)
        if j % 10 == 0: print('persons', j, len(B.rec), flush=True)
    near, far, size = things(); print(len(near), 'near things', collections.Counter(x[2] for x in near), len(far), 'real far things', collections.Counter(x[2] for x in far), flush=True)
    side = lambda box: (lambda w, cx: cx + (1 if cx + max(60, 2 * w) + 50 < 1280 else -1) * max(60.0, 2 * w))(box[2] - box[0], (box[0] + box[2]) / 2.0)
    for j, (p, box, cl) in enumerate(near):                                                                  # non-person things, shrunk like the persons
        im = rd(p); fp = ((box[0] + box[2]) / 2.0, float(box[3])); sz = size(box); fn = (side(box), fp[1])
        for ht in SIZES:
            Z = C.HK / ht; npic[cl, ht] += 1
            B.add(os.path.basename(p), f'obj {ht}', Z, [(x, f_, Z) for x, f_ in burst(im, fp, sz / ht)], 3.0, 3.0, cls=cl, pic=f'{cl}{ht}_{npic[cl, ht]}' if npic[cl, ht] == 2 and ht == 10 else None)
            B.add(os.path.basename(p), f'ofree {ht}', Z, [(x, f_, Z) for x, f_ in burst(im, fn, sz / ht)], 3.0, 3.0, cls=None)
        if j % 10 == 0: print('things', j, len(B.rec), flush=True)
    for j, (p, box, cl) in enumerate(far):                                                                   # REAL far things (single picture: only the single-image methods mean anything here)
        im = rd(p); fp = ((box[0] + box[2]) / 2.0, float(box[3])); Z = C.HK / size(box)
        B.add(os.path.basename(p), 'realobj', Z, [(im, fp, Z)], 3.0, 3.0, cls=cl, pic=f'real_{cl}_{j}' if j in (0, 12) else None); B.add(os.path.basename(p), 'realofree', Z, [(im, (side(box), fp[1]), Z)], 3.0, 3.0, cls=None)
    B.done(out, 'sim')


def auc(pos, neg):
    """probability that a crop with the thing scores higher than a crop without (ties count half)"""
    if not len(pos) or not len(neg): return float('nan')
    p, n = np.asarray(pos, float), np.asarray(neg, float); o = np.argsort(np.concatenate([p, n]), kind='mergesort'); v = np.concatenate([p, n])[o]; rk = np.empty(len(v)); i = 0
    while i < len(v):
        j = i
        while j + 1 < len(v) and v[j + 1] == v[i]: j += 1
        rk[i:j + 1] = (i + j) / 2.0 + 1; i = j + 1
    r = np.empty(len(v)); r[o] = rk; return float((r[:len(p)].sum() - len(p) * (len(p) + 1) / 2) / (len(p) * len(n)))


def generic(rec, ms, groups):
    """not person-specific: is a crop with a thing told from a crop without (AUC), by CLIP's object probability (1 - background prompts), by the segmenter's
    'any thing class' probability and, for comparison, by its person probability; and CLIP's right-class rate"""
    for title, pos, neg in groups:
        P = [r for r in rec if pos(r)]; Ng = [r for r in rec if neg(r)]
        if not P or not Ng: continue
        n = sum(1 for r in P if r['m'] == 'bilinear'); print(f"\n(c2) {title} ({n} crops with, {sum(1 for r in Ng if r['m'] == 'bilinear')} without): with-vs-without AUC and CLIP's right-class rate"); print("| method | CLIP object prob. AUC | segmenter 'thing' AUC | segmenter 'person' AUC | CLIP right class % (crops whose class CLIP knows) | CLIP names a thing on crops without % |"); print('|---|---|---|---|---|---|')
        for m in ms:
            p = [r for r in P if r['m'] == m]; q = [r for r in Ng if r['m'] == m]
            if not p: continue
            kn = [r for r in p if r.get('cls') in KNOWN]; f = lambda k: f"{auc([r[k] for r in p], [r[k] for r in q]):.3f}" if k in p[0] else '-'
            print(f"| {m} | {f('ob')} | {f('g')} | {f('s')} | " + (f"{100 * np.mean([r['top'] == r['cls'] for r in kn]):.0f} ({len(kn)})" if kn and 'top' in kn[0] else '-') + ' | ' + (f"{100 * np.mean([not r['top'].startswith('_') for r in q]):.0f}" if 'top' in q[0] else '-') + ' |')


KNOWN = ('person', 'pole', 'tripod', 'drum', 'barrier', 'block', 'beam', 'box', 'rock', 'branch', 'bicycle', 'wheelchair', 'ladder', 'gate')


def table(out):
    T = load(os.path.join(REPO, 'solution_v26', 'far25.json'))['single']['threshold']; pct = lambda v: f'{100 * np.mean(v):.0f}' if len(v) else '-'

    def matched(rec, neg):
        """per method: the threshold with the same false rate on this set's person-free crops as bilinear at far25's threshold"""
        by = collections.defaultdict(list)
        for r in rec:
            if neg(r): by[r['m']].append(r['s'])
        if 'bilinear' not in by: return {}, 0.0
        fpr = float(np.mean(np.array(by['bilinear']) > T)); th = {}
        for m, v in by.items():
            v = np.sort(v)[::-1]; k = int(round(fpr * len(v))); th[m] = float(v[k]) if k < len(v) else float(v[-1])      # the k largest are above it
        return th, fpr
    for name in ('ride', 'ext', 'sim'):
        p = os.path.join(out, name + '.json')
        if not os.path.exists(p): continue
        D = load(p); rec = D['rec']; ms = [m for m in sr12.METHODS if any(r['m'] == m for r in rec)]; neg = (lambda r: r['target'] in ('clear', 'side', 'pole')) if name == 'ride' else (lambda r: r['target'].startswith('free'))
        th, fpr = matched(rec, neg); print(f"\n## {name}: far25 threshold {T:.4f}; bilinear's false rate on the person-free crops {100 * fpr:.1f} % ({sum(1 for r in rec if neg(r) and r['m'] == 'bilinear')} crops)")
        if name == 'ride':
            bins = [(a, a + 40) for a in range(400, 960, 40)]; g = lambda m, a, b: [r for r in rec if r['m'] == m and r['target'] == 'near' and a <= r['Z'] < b]
            print("\n(a) near worker's crop, % of pictures with the segmenter's person score above far25's threshold | above the matched threshold, per 40 m of range")
            print('| method | ' + ' | '.join(f'{a}-{b}' for a, b in bins) + ' | 520-960 all |'); print('|---|' + '---|' * (len(bins) + 1))
            print('| pictures | ' + ' | '.join(str(len(g('bilinear', a, b))) for a, b in bins) + f" | {len(g('bilinear', 520, 960))} |")
            for m in ms: print(f'| {m} | ' + ' | '.join(f"{pct([r['s'] > T for r in g(m, a, b)])} / {pct([r['s'] > th[m] for r in g(m, a, b)])}" for a, b in bins) + f" | {pct([r['s'] > T for r in g(m, 520, 960)])} / {pct([r['s'] > th[m] for r in g(m, 520, 960)])} |")
            print('\n(a2) median person score x 1000 (near worker), per 40 m'); print('| method | ' + ' | '.join(f'{a}-{b}' for a, b in bins) + ' |'); print('|---|' + '---|' * len(bins))
            for m in ms: print(f'| {m} | ' + ' | '.join(f"{1e3 * np.median([r['s'] for r in g(m, a, b)]):.1f}" if g(m, a, b) else '-' for a, b in bins) + ' |')
            if 'pp' in rec[0]:
                print("\n(a3) CLIP on the enhanced crop, near worker: median person probability / % of pictures where 'person' is the top name, per 80 m"); b2 = [(a, a + 80) for a in range(400, 960, 80)]
                print('| method | ' + ' | '.join(f'{a}-{b}' for a, b in b2) + ' | person top on person-free crops |'); print('|---|' + '---|' * (len(b2) + 1))
                for m in ms: print(f'| {m} | ' + ' | '.join(f"{np.median([r['pp'] for r in g(m, a, b)]):.2f} / {pct([r['top'] == 'person' for r in g(m, a, b)])}" if g(m, a, b) else '-' for a, b in b2) + f" | {pct([r['top'] == 'person' for r in rec if r['m'] == m and neg(r)])} |")
            for lo, hi in ((520, 700), (700, 960)):
                generic(rec, ms, [(f'ride, near worker at {lo}-{hi} m against the side crops of the same pictures\' range', lambda r: r['target'] == 'near' and lo <= r['Z'] < hi, lambda r: r['target'] == 'side' and lo <= r['Z'] < hi)])
            generic(rec, ms, [('ride, tripod at 200-700 m (it stands behind the workers: partly hidden) against all side crops', lambda r: r['target'] == 'tripod', lambda r: r['target'] == 'side')])
            print('\n(d) person-free crops of the ride: % with the person score above far25\'s threshold (crops), and the matched threshold x 1000'); kinds = ('clear', 'side', 'pole')
            print('| method | ' + ' | '.join(f"{k} ({sum(1 for r in rec if r['m'] == 'bilinear' and r['target'] == k)})" for k in kinds) + ' | all | matched thr | 99th pct score on poles x 1000 |'); print('|---|---|---|---|---|---|---|')
            for m in ms:
                po = [r['s'] for r in rec if r['m'] == m and r['target'] == 'pole']
                print(f'| {m} | ' + ' | '.join(pct([r['s'] > T for r in rec if r['m'] == m and r['target'] == k]) for k in kinds) + f" | {pct([r['s'] > T for r in rec if r['m'] == m and neg(r)])} | {1e3 * th[m]:.2f} | {1e3 * np.percentile(po, 99):.1f} |" if po else '')
        else:
            pk = sorted({r['target'].split(' ', 1)[1] for r in rec if r['target'].startswith('person ')}, key=lambda k: float(k.split('-')[0])); g = lambda m, k, w: [r for r in rec if r['m'] == m and r['target'] == f'{w} {k}']
            print(f"\n(c) {'REAL far persons' if name == 'ext' else 'SIMULATED far bursts of persons'} (RailGoerl24), by height in px: % named by the segmenter at far25's threshold | at the matched threshold; false % at far25's threshold on person-free crops")
            print('| method | ' + ' | '.join(f"{k} px ({len(g('bilinear', k, 'person'))})" for k in pk) + ' | all persons | false: ' + ' / '.join(pk) + ' | matched thr x 1000 |' + (' CLIP person top: persons / free |' if 'pp' in rec[0] else '')); print('|---|' + '---|' * (len(pk) + 3 + ('pp' in rec[0])))
            for m in ms:
                allp = [r for r in rec if r['m'] == m and r['target'].startswith('person')]
                print(f'| {m} | ' + ' | '.join(f"{pct([r['s'] > T for r in g(m, k, 'person')])} / {pct([r['s'] > th[m] for r in g(m, k, 'person')])}" for k in pk) + f" | {pct([r['s'] > T for r in allp])} / {pct([r['s'] > th[m] for r in allp])} | " + ' / '.join(pct([r['s'] > T for r in g(m, k, 'free')]) for k in pk) + f' | {1e3 * th[m]:.2f} |'
                      + (f" {pct([r['top'] == 'person' for r in allp])} / {pct([r['top'] == 'person' for r in rec if r['m'] == m and neg(r)])} |" if 'pp' in rec[0] else ''))
            generic(rec, ms, [('persons', lambda r: r['target'].startswith('person '), lambda r: r['target'].startswith('free '))] + ([('things, simulated far', lambda r: r['target'].startswith('obj '), lambda r: r['target'].startswith('ofree ')), ('things, REAL far', lambda r: r['target'] == 'realobj', lambda r: r['target'] == 'realofree')] if name == 'sim' else []))
            if name == 'sim':
                cl = sorted({r['cls'] for r in rec if r['target'].startswith('obj ')}); print("\n(c3) simulated far things: CLIP's top name is the right class, % per class (classes CLIP has a prompt for)"); print('| method | ' + ' | '.join(f"{c} ({sum(1 for r in rec if r['m'] == 'bilinear' and r['target'].startswith('obj ') and r['cls'] == c)})" for c in cl) + ' |'); print('|---|' + '---|' * len(cl))
                for m in ms: print(f'| {m} | ' + ' | '.join(pct([r['top'] == c for r in rec if r['m'] == m and r['target'].startswith('obj ') and r['cls'] == c]) for c in cl) + ' |')
        print('\n(e) milliseconds per crop on this machine (median, 95th pct; the enhancement alone, before the segmenter\'s crop pass)'); print('| ' + ' | '.join(ms) + ' |'); print('|' + '---|' * len(ms)); print('| ' + ' | '.join(f"{D['ms'][m][0]:.0f}, {D['ms'][m][1]:.0f}" if m in D['ms'] else '-' for m in ms) + ' |')


if __name__ == '__main__':
    mode, out = sys.argv[1], sys.argv[2]; ms = sys.argv[3:] or sr12.METHODS
    MAIN = [m for m in sr12.METHODS if m not in ('lanczos', 'gamma', 'mf_med9', 'mf_mean5_usm')]
    dict(ride=lambda: ride(out, sys.argv[3:] or MAIN), ext=lambda: ext(out, ms if sys.argv[3:] else sr12.METHODS[:8]), sim=lambda: sim(out, sys.argv[3:] or MAIN), table=lambda: table(out))[mode]()
