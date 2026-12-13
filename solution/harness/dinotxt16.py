"""Step 16: DINO with text as a namer. dino.txt ('DINOv2 Meets Text', Jose et al., arXiv 2412.16334): a text encoder trained against the frozen
DINOv2 ViT-L/14 with registers; official release in facebookresearch/dinov2 (torch.hub entry dinov2_vitl14_reg4_dinotxt_tet1280d20h24l, code and
weights Apache-2.0; backbone 1.13 GB, vision head 101 MB, text encoder 2.0 GB, BPE vocabulary with its own licence file). Loaded with
TORCH_HOME=<own folder>; nothing is trained. Study only (not in the system). Never reads evaluate.py.
    TORCH_HOME=dir python dinotxt16.py run OUT [split=DEV]     (GPU) the regions of dino16.py names (OUT/names_<split>.json: confirmed tracks of the strip
                                                              detector) and, for the ride, crops at the labelled places -> OUT/dinotxt_<split>.json
    python dinotxt16.py table OUT [split=DEV]                 one table with CLIP plain, CLIP ring and the DINO k-NN namer (dino16.py knn)
    python dinotxt16.py two OUT [split=DEV]                   the name in two steps (k-NN: a thing or not; dino.txt inside that half) against the one softmax
    python dinotxt16.py roll OUT [split=DEV]                  the log-odds 'thing against background' smoothed per track: does it rank things above switch parts?
    TORCH_HOME=dir python dinotxt16.py picture OUT OUT.jpg pn:picture:track ...
  crop     the 224 px crop CLIP gets (today's box around the region's foot), plain
  (a) crop   text against the crop's class token + patch average (the model's encode_image)
  (b) region text (its patch-aligned half) against the mean of the crop's patch tokens inside the region's ellipse
  prompts  CLIP's 14 classes in CLIP's wording + CLIP's background prompts + 'clear railway track', 'track furniture', 'a railway switch part'
A name = the best prompt is a class prompt (no probability level: the model's temperature is not used)."""
import collections, json, os, sys, time

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from common import package, load, save
from variants import dino16 as D
from variants import highlight as HL
from variants.naming import CLASSES, BACK, sbin
from variants.veto import SWITCH, CROSS

BG = list(BACK) + list(SWITCH) + list(CROSS) + ['clear railway track', 'track furniture', 'a railway switch part']
TEXT = [f'a photo of a {CLASSES[n]} on a railway track' for n in CLASSES] + [f'a photo of {b}' for b in BG]; NAMES = list(CLASSES)
INFRA = ['rail switch points', 'a switch blade', 'a switch frog', 'a switch motor', 'a point machine', 'a check rail', 'level crossing paving', 'clear railway track']      # step 2b of the two-step name: what a region that is NOT a thing is called
SCENE = ['a railway switch', 'a plain railway track']                                                                              # the scene answer, reported beside the name ('at a switch')


class DinoTxt:
    def __init__(self):
        import torch
        self.t = torch; self.m = torch.hub.load('facebookresearch/dinov2', 'dinov2_vitl14_reg4_dinotxt_tet1280d20h24l').cuda().eval()
        sys.path.insert(0, os.path.join(torch.hub.get_dir(), 'facebookresearch_dinov2_main'))
        from dinov2.hub.dinotxt import get_tokenizer
        tok = get_tokenizer().tokenize(TEXT + [f'a photo of {b}' for b in INFRA + SCENE]).cuda()
        with torch.no_grad(), torch.autocast('cuda', dtype=torch.float16): T = self.m.encode_text(tok).float()
        h = T.shape[1] // 2; n = len(TEXT); self.Xc = torch.nn.functional.normalize(T[n:], dim=-1); self.Xp = torch.nn.functional.normalize(T[n:, h:], dim=-1); T = T[:n]      # INFRA + SCENE prompts apart: the one-step answer keeps its prompt set
        self.Tc = torch.nn.functional.normalize(T, dim=-1); self.Tp = torch.nn.functional.normalize(T[:, h:], dim=-1)      # first half: class token, second half: patches
        self.scale = float(self.m.logit_scale.exp())                # the model's own temperature: log-odds 'a thing against background' = logsumexp over the class prompts - logsumexp over the background prompts
        self.mean = torch.tensor([0.485, 0.456, 0.406], device='cuda').view(1, 3, 1, 1); self.std = torch.tensor([0.229, 0.224, 0.225], device='cuda').view(1, 3, 1, 1)

    def __call__(self, crops, masks):
        """224 px BGR crops + (16, 16) bool patch masks -> per crop (index of the best prompt for the whole crop, for the region, the two score vectors)"""
        t = self.t; x = t.from_numpy(np.ascontiguousarray(np.stack(crops)[..., ::-1])).cuda().permute(0, 3, 1, 2).float() / 255.0; x = (x - self.mean) / self.std
        with t.no_grad(), t.autocast('cuda', dtype=t.float16):
            c, p = self.m.get_visual_class_and_patch_tokens(x); c = c.float(); p = p.float()
        F = t.nn.functional; e = F.normalize(t.cat([c, p.mean(1)], -1), dim=-1); sc = e @ self.Tc.T; mk = t.from_numpy(np.stack(masks).reshape(len(crops), -1)).cuda().float()
        r = F.normalize((p * mk[..., None]).sum(1) / mk.sum(1, keepdim=True).clamp(min=1), dim=-1); sr = r @ self.Tp.T; self.extra = ((e @ self.Xc.T).cpu().numpy(), (r @ self.Xp.T).cpu().numpy())      # scores of the INFRA + SCENE prompts: whole crop, region
        return sc.argmax(1).cpu().numpy(), sr.argmax(1).cpu().numpy(), sc.cpu().numpy(), sr.cpu().numpy(), (F.normalize(p, dim=-1) @ self.Tp.T).cpu().numpy()


def ell_mask(bx, el):
    """the 16 x 16 patches of the crop whose middle lies inside the region's ellipse (the ring's size); never empty"""
    (cu, cv), (a, b), ang, _, _ = el; k = 224.0 / bx[2]; m = np.zeros((224, 224), np.uint8)
    cv2.ellipse(m, (int(round((cu - bx[0]) * k)), int(round((cv - bx[1]) * k))), (int(max(D.MIN_AX, D.RING * a * k + 2)), int(max(D.MIN_AX, D.RING * b * k + 2))), ang, 0, 360, 1, -1)
    q = m[7::14, 7::14].astype(bool)
    if not q.any(): q[int(np.clip((cv - bx[1]) * k / 14, 0, 15)), int(np.clip((cu - bx[0]) * k / 14, 0, 15))] = True
    return q


def name(k): return NAMES[k] if k < len(NAMES) else None


def run(od, split):
    M = DinoTxt(); R = load(os.path.join(od, f'names_{split}.json')); TRK = {}; out = []; ms = []; img = {}
    for r in R:
        if r['pn'] not in TRK: TRK[r['pn']] = ({f['i']: f for f in load(os.path.join(od, f"tr_{r['pn']}.json"))['frames']}, {f['i']: f for f in package(r['pn'])['frames']})
        fr = TRK[r['pn']][0][r['i']]; t = next(q for q in fr['tr'] if q['id'] == r['id']); key = (r['pn'], r['i'])
        if key not in img: img.clear(); im = cv2.imread(TRK[r['pn']][1][r['i']]['img']); img[key] = cv2.resize(im, (1280, 720)) if im.shape[1] != 1280 else im
        bx = D.crop_box(t['el'], t['s']); c = HL.cut(img[key], bx); t0 = time.perf_counter(); kc, kr, sc, sr, _ = M([c], [ell_mask(bx, t['el'])]); M.t.cuda.synchronize(); ms.append(1e3 * (time.perf_counter() - t0))
        lo = lambda v: float(np.logaddexp.reduce(M.scale * v[:len(NAMES)]) - np.logaddexp.reduce(M.scale * v[len(NAMES):]))
        out.append(dict(pn=r['pn'], i=r['i'], id=r['id'], dt_crop=name(int(kc[0])), dt_region=name(int(kr[0])), top_crop=TEXT[int(kc[0])], top_region=TEXT[int(kr[0])], lo_crop=lo(sc[0]), lo_region=lo(sr[0]), sc=[round(float(x), 4) for x in sc[0]], sr=[round(float(x), 4) for x in sr[0]], xc=[round(float(x), 4) for x in M.extra[0][0]], xr=[round(float(x), 4) for x in M.extra[1][0]]))
    far = []
    if split == 'DEV':                                             # the ride's labelled places as the far crop would show them: plain crops at the truth, every 5th picture
        from variants.naming import Namer
        N = Namer(res=1.0, tau=0.5, fast=True, extra_bg=SWITCH + CROSS); pk = package('ride'); g = D16.RIDE_G; U = {q['i']: q['uc'] for q in np.load(os.path.join(od, 'a_ride.npz'), allow_pickle=True)['frames']}
        things = [dict(name=o['name'], cls=o['cls'], s=o['s'], lat=o.get('lat', 0.0)) for o in pk['objects']] + [dict(name='motor_cover', cls='motor cover', s=1031.0, lat=0.0)] + [dict(name=f'switch_echo_{k}', cls='switch echo', s=s_, lat=0.0) for k, s_ in enumerate(pk['switches'])]
        for f in pk['frames'][::5]:
            if f['i'] not in U: continue
            im = cv2.imread(f['img'])
            for o in things:
                z = o['s'] - f['odo']
                if not 35 <= z <= 950: continue
                v = g['V_H'] + g['F_FOOT'] / z; s = g['F_PX'] / z; u = float(U[f['i']][int(min(v, 719))]) + o['lat'] * s; bx = N.box(u, v, z, g['F_PX']); c = HL.cut(im, bx)
                el = ((u, v - 0.9 * s), (0.5 * s, 0.9 * s), 90.0, v, None); kc, kr, _, _, _ = M([c], [ell_mask(bx, el)]); p = np.exp(100 * N.T @ N.encode([c])[0]); p /= p.sum(); j = int(np.argmax(p))
                far.append(dict(name=o['name'], cls=o['cls'], z=round(z), i=f['i'], dt_crop=name(int(kc[0])), dt_region=name(int(kr[0])), clip=N.names[j] if j < N.ncls and p[j] >= N.tau else None, clip_top=N.names[j] if j < N.ncls else None))
    save(os.path.join(od, f'dinotxt_{split}.json'), dict(recs=out, far=far, ms=[float(np.median(ms)), float(np.percentile(ms, 95))])); print(f'{len(out)} regions, {len(far)} ride crops; dino.txt per crop (batch 1, fp16): {np.median(ms):.1f} ms median, {np.percentile(ms, 95):.1f} p95')


def table(od, split):
    Q = load(os.path.join(od, f'dinotxt_{split}.json')); DT = {(r['pn'], r['i'], r['id']): r for r in Q['recs']}; C = load(os.path.join(od, f'names_{split}.json')); B = ['4-8', '8-12', '12-20', '20-40', '40-80', '80+']
    K = {}
    for m in ('v2', 'v3'):
        try: K[m] = {(r['pn'], r['i'], r['id']): r for t in ((['DEV', 'ride'] if split == 'DEV' else [split])) for r in D16.knn(od, m, t) if r['kind'] == 'track'}
        except Exception as e: print('k-NN', m, 'not available:', type(e).__name__)
    R = [dict(r, **DT[(r['pn'], r['i'], r['id'])], **{f'knn_{m}': K[m][(r['pn'], r['i'], r['id'])]['knn'] for m in K if (r['pn'], r['i'], r['id']) in K[m]}) for r in C if (r['pn'], r['i'], r['id']) in DT]
    cols = [('CLIP plain', 'plain'), ('CLIP ring', 'ring'), ('dino.txt crop', 'dt_crop'), ('dino.txt region', 'dt_region')] + [(f'k-NN {m}', f'knn_{m}') for m in K]
    print(f'== {split}: namers on the confirmed tracks of the strip detector; right class, % of track-pictures (' + ' | '.join(c for c, _ in cols) + f'); dino.txt {Q["ms"][0]:.1f} ms per crop on the T4 (p95 {Q["ms"][1]:.1f})')
    for nm, sel in (('persons', lambda r: r['cls'] == 'person'), ('non-person objects', lambda r: r['cls'] not in (None, 'person', 'motor cover', 'tripod'))):
        for b in range(6):
            S = [r for r in R if r['on'] and r['pn'] != 'ride' and sel(r) and sbin(r['s']) == b]
            if S: print(f'   {nm:18s} {B[b]:6s} n {len(S):4d}: ' + ' | '.join(f"{100 * np.mean([r.get(k) == r['cls'] for r in S]):3.0f}" for _, k in cols))
    for c in sorted({r['cls'] for r in R if r['cls'] and r['pn'] != 'ride'}):
        S = [r for r in R if r['cls'] == c and r['pn'] != 'ride']; print(f'      {c:12s} n {len(S):4d}: ' + ' | '.join(f"{100 * np.mean([r.get(k) == c for r in S]):3.0f}" for _, k in cols))
    thing = lambda r, k: r.get(k) is not None and r.get(k) not in D.KCLS[-2:]
    for nm, sel in (('false, switch zone', lambda r: not r['near'] and not r.get('sim') and 'switch' in r['zone'] and r['pn'] != 'ride'), ('false, elsewhere', lambda r: not r['near'] and not r.get('sim') and 'switch' not in r['zone'] and r['pn'] != 'ride'),
                    ('ride: false, switch zone', lambda r: not r['near'] and 'switch' in r['zone'] and r['pn'] == 'ride'), ('ride: false, elsewhere', lambda r: not r['near'] and 'switch' not in r['zone'] and r['pn'] == 'ride'), ('ride: motor cover', lambda r: r['cls'] == 'motor cover')):
        S = [r for r in R if sel(r)]
        if S: print(f'   {nm:26s} n {len(S):4d}, given a thing name: ' + ' | '.join(f"{100 * np.mean([thing(r, k) for r in S]):3.0f}" for _, k in cols) + f"; dino.txt crop says {dict(collections.Counter(r['top_crop'][11:] for r in S).most_common(3))}")
    if Q['far']:
        print('the ride at its labelled places (plain crops at the truth, every 5th picture): right class, % (CLIP plain at tau 0.5 | CLIP best prompt | dino.txt crop | dino.txt region); for the motor cover and the switch echoes: % given a thing name')
        for o in sorted({r['name'] for r in Q['far']}):
            for a, b in ((35, 150), (150, 385), (385, 500), (500, 700), (700, 950)):
                S = [r for r in Q['far'] if r['name'] == o and a <= r['z'] < b]
                if not S: continue
                f = (lambda r, k: r[k] == r['cls']) if S[0]['cls'] in NAMES else (lambda r, k: r[k] is not None)
                print(f"   {o:16s} {a:3d}-{b:3d} m n {len(S):3d}: " + ' | '.join(f"{100 * np.mean([f(r, k) for r in S]):3.0f}" for k in ('clip', 'clip_top', 'dt_crop', 'dt_region')) + f"   dino.txt crop says {dict(collections.Counter(str(r['dt_crop']) for r in S).most_common(2))}")


def roll(od, split):
    """the user's question for the next step: does a track's dino.txt log-odds 'thing against background', smoothed over the track, rank things above
    switch parts? Per track (every 3rd picture is scored: one sample per 0.6 s), causal: the value of this picture, the rolling mean over the last
    1 / 2 / 3 / 5 samples (0.6 / 1.2 / 1.8 / 3 s), the rolling mean of the upper envelope (running maximum that decays by 10 % of its height per
    sample), and the sum so far. AUC over track-pictures: things (at a labelled thing or person) against false tracks of drives (all, and in switch zones)."""
    Q = load(os.path.join(od, f'dinotxt_{split}.json')); DT = {(r['pn'], r['i'], r['id']): r for r in Q['recs']}; C = [r for r in load(os.path.join(od, f'names_{split}.json')) if (r['pn'], r['i'], r['id']) in DT]
    T = collections.defaultdict(list)
    for r in sorted(C, key=lambda r: r['i']): T[(r['pn'], r['id'])].append(dict(r, **DT[(r['pn'], r['i'], r['id'])]))
    def auc(p, n):
        s_ = np.array(p + n); y = np.array([1] * len(p) + [0] * len(n)); o = np.argsort(s_); rk = np.empty(len(s_)); rk[o] = np.arange(len(s_)); return float((rk[y == 1].mean() - (len(p) - 1) / 2) / max(len(n), 1))
    drive = lambda pn: pn != 'ride' and package(pn)['sim']['kind'] == 'drive'
    print(f'== {split}: dino.txt log-odds thing against background on the tracks of the strip detector, smoothed per track (causal). AUC things | non-person things against false tracks of drives; things against false tracks in switch zones; n things / false / false at switches')
    for key in ('lo_crop', 'lo_region'):
        for nm, f in [('this picture', lambda v, k: v[k])] + [(f'rolling mean {0.6 * w:.1f} s', (lambda w: lambda v, k: float(np.mean(v[max(0, k - w + 1):k + 1])))(w)) for w in (2, 3, 5)] + [(f'envelope mean {0.6 * w:.1f} s', (lambda w: lambda v, k: float(np.mean(env(v)[max(0, k - w + 1):k + 1])))(w)) for w in (2, 3, 5)] + [('sum so far', lambda v, k: float(np.sum(v[:k + 1])))]:
            P = []; PO = []; N = []; NS = []; RS = []
            for (pn, tid), L in T.items():
                v = [r[key] for r in L]
                for k, r in enumerate(L):
                    x = f(v, k)
                    if r['on'] and r['on'] not in ('motor_cover', 'bystander') and pn != 'ride': P.append(x); PO += [x] if r['cls'] != 'person' else []
                    elif not r['near'] and not r.get('sim') and drive(pn): N.append(x); NS += [x] if 'switch' in r['zone'] else []
                    elif pn == 'ride' and (not r['near'] or r['on'] == 'motor_cover'): RS.append(x)
            if not N or not P: continue
            print(f"   {key[3:]:6s} {nm:20s}: {auc(P, N):.3f} | {auc(PO, N) if PO else float('nan'):.3f}; {auc(P, NS) if NS else float('nan'):.3f}; n {len(P)} / {len(N)} / {len(NS)}; median thing {np.median(P):+.2f}, false {np.median(N):+.2f}" + (f", the ride's switch regions and motor cover {np.median(RS):+.2f} (n {len(RS)}; share above the things' median: {100 * np.mean(np.array(RS) > np.median(P)):.0f} %)" if RS else ''))


def two(od, split):
    """the name in two steps against the one softmax, on the strip detector's tracks: (1) thing or not = the k-NN 'a thing' share (DINOv3 features,
    store without the own recording) >= 0.5; (2a) a thing: dino.txt chooses among the THING prompts only, patches inside the ring; (2b) not a thing:
    dino.txt chooses among the INFRA prompts only -> 'infrastructure: <that>'. Beside it the scene answer of the whole crop ('at a switch')."""
    Q = load(os.path.join(od, f'dinotxt_{split}.json')); DT = {(r['pn'], r['i'], r['id']): r for r in Q['recs']}; C = [r for r in load(os.path.join(od, f'names_{split}.json')) if (r['pn'], r['i'], r['id']) in DT]
    K = {(r['pn'], r['i'], r['id']): r for t in (['DEV', 'ride'] if split == 'DEV' else [split]) for r in D16.knn(od, 'v3', t) if r['kind'] == 'track'}; nc = len(NAMES); G = collections.OrderedDict()
    for r in C:
        d = DT[(r['pn'], r['i'], r['id'])]; k = K.get((r['pn'], r['i'], r['id']))
        if k is None or 'sr' not in d: continue
        thing = k['thing'] >= 0.5; t2 = NAMES[int(np.argmax(d['sr'][:nc]))] if thing else 'infrastructure: ' + INFRA[int(np.argmax(d['xr'][:len(INFRA)]))]; sw = d['xc'][len(INFRA)] > d['xc'][len(INFRA) + 1]
        if r['on'] and r['on'] not in ('motor_cover', 'bystander') and r['pn'] != 'ride': g = f"{r['cls']}{' (lying or walking, tracks only)' if r['cls'] == 'person' else ''}, {'at a switch' if 'switch' in r['zone'] else 'plain track'} (label)"
        elif r['on'] == 'motor_cover': g = 'ride: motor cover'
        elif not r['near'] and not r.get('sim'): g = ('ride: ' if r['pn'] == 'ride' else '') + ('false region in a switch zone' if 'switch' in r['zone'] else 'false region elsewhere')
        else: continue
        G.setdefault(g, []).append((r['cls'], d['dt_region'], d['dt_crop'], t2, thing, sw))
    print(f'== {split}: the name of a track-picture, one softmax over things + backgrounds (ring patches | whole crop) against two steps (k-NN thing share, then dino.txt inside that half); for things: right class %; scene answer = share called "a railway switch"')
    for g, v in sorted(G.items()):
        c0 = v[0][0]; head = f'   {g:58s} n {len(v):4d}: '
        if c0: print(head + f"one step {100 * np.mean([a == c for c, a, _, _, _, _ in v]):3.0f} | {100 * np.mean([b == c for c, _, b, _, _, _ in v]):3.0f} %, two steps {100 * np.mean([t == c for c, _, _, t, _, _ in v]):3.0f} % (k-NN says a thing in {100 * np.mean([x[4] for x in v]):.0f} %; two-step answers {dict(collections.Counter(x[3] for x in v).most_common(3))}); scene 'switch' {100 * np.mean([x[5] for x in v]):.0f} %")
        else: print(head + f"given a thing name: one step {100 * np.mean([x[1] is not None for x in v]):3.0f} | {100 * np.mean([x[2] is not None for x in v]):3.0f} %, two steps {100 * np.mean([x[4] for x in v]):3.0f} %; two-step answers {dict(collections.Counter(x[3] for x in v).most_common(4))}; scene 'switch' {100 * np.mean([x[5] for x in v]):.0f} %")


def env(v, decay=0.1):
    """upper envelope: a running maximum that falls back towards the new value by `decay` of the gap per sample"""
    out = []; e = None
    for x in v: e = x if e is None or x >= e else e - decay * (e - x); out.append(e)
    return out


def picture(od, dst, specs, hw=300):
    """per region: the crop CLIP gets with the ring | the patch-level text map 'best class prompt minus best background prompt' | the answers of every namer"""
    from variants.naming import Namer
    M = DinoTxt(); N = Namer(res=1.0, tau=0.5, fast=True, extra_bg=SWITCH + CROSS); rows = []; K = {}
    for m in ('v2', 'v3'):
        try: K[m] = [r for t in ('DEV', 'ride') for r in D16.knn(od, m, t) if r['kind'] == 'track']
        except Exception: pass
    near = lambda m, pn, i, tid: min((r for r in K[m] if r['pn'] == pn and r['id'] == tid), key=lambda r: abs(r['i'] - i), default=None)      # the track's embedded picture nearest to this one (every 3rd is embedded)
    for sp in specs:
        pn, i, tid = sp.split(':'); i, tid = int(i), int(tid); fr = next(f for f in load(os.path.join(od, f'tr_{pn}.json'))['frames'] if f['i'] == i); t = next(q for q in fr['tr'] if q['id'] == tid)
        im = cv2.imread(next(f for f in package(pn)['frames'] if f['i'] == i)['img']); im = cv2.resize(im, (1280, 720)) if im.shape[1] != 1280 else im; bx = D.crop_box(t['el'], t['s']); c = HL.cut(im, bx); cr = D.ring(c, bx, t['el'])
        kc, kr, sc, sr, pm = M([c], [ell_mask(bx, t['el'])]); d = (pm[0][:, :len(NAMES)].max(1) - pm[0][:, len(NAMES):].max(1)).reshape(16, 16); hm = cv2.applyColorMap(np.clip(127 + 1200 * np.kron(d, np.ones((14, 14))), 0, 255).astype(np.uint8), cv2.COLORMAP_TURBO)
        E = N.encode([c, cr]); a = []
        for e in E: p = np.exp(100 * N.T @ e); p /= p.sum(); j = int(np.argmax(p)); a.append(f"{N.names[j] if j < N.ncls else 'background'} {p[j]:.2f}")
        th = next((h for h in fr['th'] if h['name'] == t['on']), None); txt = [f"{pn} picture {i}: {th['cls'] if th else 'nothing labelled'} ({t['z']:.0f} m, {t['zone']})", f'CLIP plain: {a[0]}', f'CLIP ring: {a[1]}', f'dino.txt crop: {TEXT[int(kc[0])][11:]}', f'dino.txt region: {TEXT[int(kr[0])][11:]}'] + [f"k-NN DINO{m}: {q['knn']} ({q['share']:.2f})" for m in K for q in [near(m, pn, i, tid)] if q]
        P = np.zeros((hw, 330, 3), np.uint8)
        for n, s_ in enumerate(txt): cv2.putText(P, s_[:52], (4, 20 + 22 * n), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 255) if n else (120, 255, 255), 1, cv2.LINE_AA)
        rows.append(np.concatenate([cv2.resize(cr, (hw, hw)), cv2.resize(hm, (hw, hw), interpolation=cv2.INTER_NEAREST), P], 1))
    cols = 2 if len(rows) > 4 else 1; rows += [np.zeros_like(rows[0])] * (-len(rows) % cols)
    cv2.imwrite(dst, np.concatenate([np.concatenate(rows[k::cols], 0) for k in range(cols)], 1), [cv2.IMWRITE_JPEG_QUALITY, 88])


if __name__ == '__main__':
    cmd, od = sys.argv[1], sys.argv[2]; kw = dict(a.split('=', 1) for a in sys.argv[3:] if '=' in a); rest = [a for a in sys.argv[3:] if '=' not in a]
    sys.argv = sys.argv[:1] + ['none', od]
    import dino16 as D16
    if cmd == 'run': run(od, kw.get('split', 'DEV'))
    elif cmd == 'table': table(od, kw.get('split', 'DEV'))
    elif cmd == 'roll': roll(od, kw.get('split', 'DEV'))
    elif cmd == 'two': two(od, kw.get('split', 'DEV'))
    elif cmd == 'picture': picture(od, rest[0], rest[1:])
