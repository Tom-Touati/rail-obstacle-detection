"""Step 18 (night 2): a LARGER ENLARGEMENT of the far crop for the segmenter's second look, read with levels taken from EXTERNAL data only.
Step 12 (sr12.py, sr12_study.py) found that 6 x / 8 x instead of 4 x raises the person AUC on real far persons and also the false rate. Here:
the levels of each enlargement are set at a FIXED false rate on external person-free crops (clear / switch / parallel / crossing places of the
external DEV drives and the same-place crops of the external person pictures), per apparent size; person pieces and any-object pieces are read
too; the rail map stays the 4 x crop's. HELD recordings are left out of every set. Never reads evaluate.py; nothing of the ride is used here.
    RG=.. RGTRUTH=.. OSDAR=.. python far18.py run OUT        (GPU) every crop at 4 x / 6 x / 8 x -> OUT/far18.json
    python far18.py table OUT [far18_x.json]                  the table; writes the levels (a prepared artefact: what, from which data, how)
    python far18.py time OUT                                  (GPU) milliseconds of the crop pass: 4 x alone, 6 x alone, both
Scores per crop (sr12.score / crop25): s = largest mean person probability over a person-sized box standing near the foot point (what crop25
reads); g = the same for the probability of ANY thing class over a square box (class-free); pp / gp = the largest connected piece of person /
any-thing probability >= 0.5 near the foot point, in source pixels (what the all-objects line reads as a body).
In a variant: install(V, zoom, levels) below (v29_s9og6 = v29_s9og + 6 x beyond 400 m, 4 x rail map kept, levels of far18_x.json)."""
import collections, glob, json, os, sys

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from common import *
import sr12

HELD_REC = {'02', '15', '37', '43', '47', '31', '34'}                  # RailGoerl24 recordings of the HELD packages (simx.py): not read
METHODS = ['bilinear', 'bilinear_x6', 'bilinear_x8']; ZOOM = dict(bilinear=4, bilinear_x6=6, bilinear_x8=8)
NEG_Z = (250.0, 330.0, 420.0, 500.0, 580.0, 660.0)                     # our-lens metres at which person-free crops are cut on the drives
DRIVES = ['x_rg11_A', 'x_rg12_A', 'x_rg13_A', 'x_rg14_A', 'x_rg46_A', 'x_rg48_A', 'x_rg54_A', 'x_rg55_A', 'x_rg57a_A']
FALSE_RATES = (0.05, 0.02)


def piece(m, hp, tv, tu, level=0.5):
    """area (source px) of the largest connected piece of m >= level whose box comes within the gate around the foot point (+- tv rows, +- tu columns, a body's height above it)"""
    n, lab, st, _ = cv2.connectedComponentsWithStats((m >= level).astype(np.uint8), connectivity=8); best = 0
    for k in range(1, n):
        x, y, w, h, a = st[k]
        if x <= sr12.FX + tu and x + w >= sr12.FX - tu and y <= sr12.FY + tv and y + h >= sr12.FY - tv - hp: best = max(best, int(a))
    return best


class Bench:
    def __init__(self, net, hk): self.enh = {m: sr12.Enhancer(m) for m in METHODS}; self.net, self.hk = net, hk; self.rec = []; self.todo = []

    def add(self, tag, target, Z, img, fp, kind, cls=None, tv=3.0, tu=3.0):
        for m, e in self.enh.items(): self.todo.append((tag, target, Z, m, e.crop([(img, fp, Z)]), tv, tu, kind, cls))
        if len(self.todo) >= 48: self.flush()

    def flush(self):
        if not self.todo: return
        crops = [t[4] for t in self.todo]; maps = np.concatenate([self.net(crops[i:i + 16]) for i in range(0, len(crops), 16)]); maps = np.stack([self.enh[t[3]].back(mp, t[2]) for t, mp in zip(self.todo, maps)])
        for j, (tag, target, Z, m, _, tv, tu, kind, cls) in enumerate(self.todo):
            hp = self.hk / Z; s = sr12.score(maps[j][0], hp, tv, tu)[0]; g = sr12.score(maps[j][1], hp, tv, tu, wide=True)[0]
            self.rec.append(dict(tag=tag, target=target, Z=round(float(Z), 1), hp=round(hp, 1), m=m, s=round(s, 5), g=round(g, 5), pp=piece(maps[j][0], hp, tv, tu), gp=piece(maps[j][1], hp, tv, tu), kind=kind, cls=cls))
        self.todo = []


def run(out):
    import sr12_study as SS
    import dino16 as S16
    net, C = SS.crop_net(); T, img, free = SS.rg_sets(); T = [t for t in T if t['stem'][:2] not in HELD_REC]; B = Bench(net, C.HK); rng = np.random.RandomState(18); n = collections.Counter()
    for t in T:                                                        # REAL far persons (the source's own pixels) and the same place in a picture without one
        for b in t['boxes']:
            h = b['box'][3] - b['box'][1]
            if b['cls'] != 'person' or b.get('truncated') or not 8 <= h <= 24 or (b['box'][2] - b['box'][0]) >= h: continue
            fp = ((b['box'][0] + b['box'][2]) / 2.0, float(b['box'][3])); Z = C.HK / h; B.add(t['stem'], 'person', Z, img(t['stem']), fp, 'real'); n['real persons'] += 1
            u = free(t, fp, h)
            if u is not None and u['stem'][:2] not in HELD_REC: B.add(u['stem'], 'free', Z, img(u['stem']), fp, 'real'); n['same-place crops'] += 1
    print(dict(n), flush=True)
    src = [(t, b['box'], b['box'][3] - b['box'][1]) for t in T for b in t['boxes'] if b['cls'] == 'person' and not b.get('truncated') and 64 <= b['box'][3] - b['box'][1] <= 90 and (b['box'][2] - b['box'][0]) < 0.6 * (b['box'][3] - b['box'][1])]
    by = collections.defaultdict(list)
    for s in src: by[s[0]['stem'][:2]].append(s)
    sel = sum(([v[j] for j in rng.permutation(len(v))[:6]] for k, v in sorted(by.items())), [])

    def shrink(im, fp, s):                                             # SIMULATED far copy: blur 0.8 x the factor, shrink, noise sd 2, JPEG 90 (step 12's recipe, one picture)
        bl = cv2.GaussianBlur(im, (0, 0), 0.8 * s); c = np.array([80.0, 100.0]); M = np.array([[1 / s, 0, c[0] - fp[0] / s], [0, 1 / s, c[1] - fp[1] / s]])
        x = cv2.warpAffine(bl, M, (160, 160), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101).astype(np.float32); x = np.clip(x + rng.normal(0, 2.0, x.shape), 0, 255).astype(np.uint8)
        return cv2.imdecode(cv2.imencode('.jpg', x, [cv2.IMWRITE_JPEG_QUALITY, 90])[1], 1), tuple(c)
    for t, box, h in sel:
        fp = ((box[0] + box[2]) / 2.0, float(box[3])); im = img(t['stem']); u = free(t, fp, h)
        for ht in (10, 13, 16, 20):
            x, f_ = shrink(im, fp, h / ht); B.add(t['stem'], 'person', C.HK / ht, x, f_, 'simulated'); n['simulated persons'] += 1
            if u is not None and u['stem'][:2] not in HELD_REC: x, f_ = shrink(img(u['stem']), fp, h / ht); B.add(u['stem'], 'free', C.HK / ht, x, f_, 'simulated')
    near, far, size = SS.things(); near = [x for x in near if os.path.basename(x[0])[:2] not in HELD_REC or 'osdar' in x[0].lower()]
    rd = lambda p: (lambda im: im if im.shape[1] == 1280 else cv2.resize(im, (1280, 720), interpolation=cv2.INTER_AREA))(cv2.imread(p))
    side = lambda box: (lambda w, cx: cx + (1 if cx + max(60, 2 * w) + 50 < 1280 else -1) * max(60.0, 2 * w))(box[2] - box[0], (box[0] + box[2]) / 2.0)
    for p, box, cl in near:                                            # non-person things, SIMULATED far copies; beside each the same picture's place without it
        im = rd(p); fp = ((box[0] + box[2]) / 2.0, float(box[3])); sz = size(box)
        for ht in (10, 13, 16, 20):
            x, f_ = shrink(im, fp, sz / ht); B.add(os.path.basename(p), 'thing', C.HK / ht, x, f_, 'simulated', cls=cl); n['simulated things'] += 1
            x, f_ = shrink(im, (side(box), fp[1]), sz / ht); B.add(os.path.basename(p), 'free', C.HK / ht, x, f_, 'simulated beside a thing')
    print(dict(n), collections.Counter(x[2] for x in near), flush=True)
    A_DIR = os.path.expanduser(os.environ.get('D18_A', '~/harness_dino/out_v3'))
    for pn in DRIVES:                                                  # person-free places on our track of the external DEV drives, by kind of track
        pk = package(pn); g = pk['geometry']; U = {q['i']: q['uc'] for q in np.load(os.path.join(A_DIR, f'a_{pn}.npz'), allow_pickle=True)['frames']}
        for f in pk['frames'][::6]:
            if f['i'] not in U or f.get('kind', 'real') != 'real': continue
            im = None; zs = [o['z'].get(str(f['i'])) if 'z' in o else o['s'] - f['odo'] for o in pk['objects']] + list(f.get('people', []))
            for Z in NEG_Z:
                v = g['V_H'] + g['F_FOOT'] / Z
                if v >= 700 or any(z is not None and abs(z - Z) <= 0.3 * Z for z in zs): continue
                if im is None: im = cv2.imread(f['img']); im = cv2.resize(im, (1280, 720)) if im.shape[1] != 1280 else im
                zn = S16.zone(pn, pk, f, Z); B.add(f"{pn}:{f['i']}", 'free', Z, im, (float(U[f['i']][int(v)]), float(v)), 'drive ' + zn); n['drive ' + zn] += 1
        print(pn, dict(n), flush=True)
    B.flush(); save(os.path.join(out, 'far18.json'), dict(rec=B.rec, n=dict(n), hk=float(C.HK), far25=json.load(open(os.path.join(REPO, 'solution_v26', 'far25.json'), encoding='utf-8'))['single']['threshold']))


def auc(p, n):
    if not len(p) or not len(n): return float('nan')
    s_ = np.concatenate([p, n]); o = np.argsort(s_, kind='stable'); rk = np.empty(len(s_)); rk[o] = np.arange(len(s_))
    for v in np.unique(s_[np.r_[False, np.diff(s_[o]) == 0]]): m = s_ == v; rk[m] = rk[m].mean()
    return float((rk[:len(p)].mean() - (len(p) - 1) / 2) / len(n))


SIZE = [(8, 11.3, '8-11 px (beyond 700 m: outside the second look)'), (11.3, 14, '11-14 px (565-700 m)'), (14, 17, '14-17 px (465-565 m)'), (17, 20, '17-20 px (400-465 m)'), (20, 25, '20-24 px (under 400 m: 4 x in every row)')]


def table(out, dst=None):
    Q = load(os.path.join(out, 'far18.json')); R = Q['rec']; hk = Q['hk']; f25 = Q['far25']; by = lambda m, f: [r for r in R if r['m'] == m and f(r)]
    neg = lambda r: r['target'] == 'free'; zoomed = lambda r: r['Z'] >= sr12.ZOOM_MIN_Z; lev = {}
    print(f"crops: {Q['n']}; far25.json's level for s (fitted on the ride's FAR set): {f25:.5f}; the larger enlargements are used beyond {sr12.ZOOM_MIN_Z:.0f} m (a person at most 20 px), nearer every method is 4 x")
    print('\n== person-free crops beyond 400 m, by kind: n | share above far25\'s level at 4 x / 6 x / 8 x | 95th and 98th percentile of s at 4 x, 6 x, 8 x')
    kinds = sorted({r['kind'] for r in R if neg(r)})
    for k in kinds + ['ALL']:
        v = {m: np.array([r['s'] for r in by(m, lambda r: neg(r) and zoomed(r) and (k == 'ALL' or r['kind'] == k))]) for m in METHODS}
        if len(v['bilinear']) >= 10: print(f"   {k:28s} {len(v['bilinear']):5d} | " + ' / '.join(f'{100 * np.mean(v[m] > f25):.1f}' for m in METHODS) + ' | ' + ', '.join(f'{np.percentile(v[m], 95):.4f} {np.percentile(v[m], 98):.4f}' for m in METHODS))
    lneg = lambda r: neg(r) and zoomed(r) and r['kind'] != 'simulated beside a thing'      # the places beside the things of other data sets are not person-free for certain (stations): shown above, not used for the levels
    N_ = {m: {q: np.array([r[q] for r in by(m, lneg)]) for q in ('s', 'g', 'pp', 'gp')} for m in METHODS}
    for fr in FALSE_RATES + ('far25',):
        lev[str(fr)] = {}
        for m in METHODS:
            f = float(np.mean(N_['bilinear']['s'] > f25)) if fr == 'far25' else fr
            lev[str(fr)][m] = dict(false_rate=round(f, 4), **{q: float(np.quantile(N_[m][q], 1 - f)) for q in ('s', 'g', 'pp', 'gp')})
    print(f"\n== levels at a fixed false rate on the external person-free crops beyond 400 m (drives by kind, same-place crops, simulated copies; {len(N_['bilinear']['s'])} crops; score s | any-thing score g | person piece px | any-thing piece px)")
    for fr, d in lev.items(): print(f"   false rate {fr} ({100 * d['bilinear']['false_rate']:.1f} %): " + '; '.join(f"{ZOOM[m]} x: {d[m]['s']:.5f} | {d[m]['g']:.4f} | {d[m]['pp']:.0f} | {d[m]['gp']:.0f}" for m in METHODS))
    for fr in [str(x) for x in FALSE_RATES] + ['far25']:
        d = lev[fr]; print(f"\n== at false rate {fr} ({100 * d['bilinear']['false_rate']:.1f} % of the person-free crops): share found, 4 x / 6 x / 8 x, by apparent size; then AUC against the person-free crops of that size")
        for nm, sel, q in (('REAL far persons, score s', lambda r: r['target'] == 'person' and r['kind'] == 'real', 's'), ('REAL far persons, person piece', lambda r: r['target'] == 'person' and r['kind'] == 'real', 'pp'),
                           ('SIMULATED far persons, score s', lambda r: r['target'] == 'person' and r['kind'] == 'simulated', 's'), ('SIMULATED far persons, person piece', lambda r: r['target'] == 'person' and r['kind'] == 'simulated', 'pp'),
                           ('SIMULATED far things, any-thing score g', lambda r: r['target'] == 'thing', 'g'), ('SIMULATED far things, any-thing piece', lambda r: r['target'] == 'thing', 'gp'), ('SIMULATED far things, person score s (a thing read as a person)', lambda r: r['target'] == 'thing', 's')):
            for lo, hi, lab in SIZE:
                P = {m: np.array([r[q] for r in by(m, lambda r: sel(r) and lo <= r['hp'] < hi)]) for m in METHODS}; Ng = {m: np.array([r[q] for r in by(m, lambda r: neg(r) and r['kind'] != 'simulated beside a thing' and lo <= r['hp'] < hi)]) for m in METHODS}
                if len(P['bilinear']) < 8: continue
                print(f"   {nm:48s} {lab:44s} n {len(P['bilinear']):4d}: " + ' / '.join(f"{100 * np.mean(P[m] > d[m][q]):3.0f}" for m in METHODS) + ' %   AUC ' + ' / '.join(f'{auc(P[m], Ng[m]):.3f}' for m in METHODS) + f" (person-free {len(Ng['bilinear'])})")
    if fr and nm:
        print('\n== simulated far things by class at the 5 % level, any-thing score g, 11-20 px: 4 x / 6 x / 8 x')
        for c in sorted({r['cls'] for r in R if r['target'] == 'thing'}):
            P = {m: np.array([r['g'] for r in by(m, lambda r: r['target'] == 'thing' and r['cls'] == c and 11.3 <= r['hp'] < 20)]) for m in METHODS}
            if len(P['bilinear']): print(f"   {c:14s} n {len(P['bilinear']):3d}: " + ' / '.join(f"{100 * np.mean(P[m] > lev['0.05'][m]['g']):3.0f}" for m in METHODS) + ' %')
    if dst:
        save(os.path.abspath(dst), dict(note='far18.py table: levels of the far crop\'s readings per enlargement at a fixed false rate on external person-free crops beyond 400 m of our lens (clear / switch / parallel / crossing places of the external DEV drives of simx.py, the same-place crops of RailGoerl24 person pictures, places beside simulated far things); HELD recordings left out; nothing of the ride. s = crop25\'s person score, g = any-thing score, pp / gp = largest person / any-thing piece in source pixels. Seed of the simulated copies and of the selection: numpy RandomState(18).',
                       zoom_min_z=sr12.ZOOM_MIN_Z, far25_level=f25, levels={fr: {str(ZOOM[m]): d[m] for m in METHODS} for fr, d in lev.items()}, crops=Q['n']), indent=1)


def timing(out):
    import time
    import torch
    import sr12_study as SS
    net, C = SS.crop_net(); rng = np.random.RandomState(0); x = [rng.randint(0, 255, (384, 384, 3)).astype(np.uint8) for _ in range(8)]
    for nb in (1, 2, 4, 8):
        ms = []
        for _ in range(25):
            t0 = time.perf_counter(); net.cn(x[:nb]); torch.cuda.synchronize(); ms.append(1e3 * (time.perf_counter() - t0))
        print(f'crop pass, {nb} crops of 384 x 384 in one batch (T4, fp16, GPU shared): {np.median(ms[5:]):.1f} ms median, {np.percentile(ms[5:], 95):.1f} p95')
    print('4 x and 6 x crops are both 384 x 384: the pass costs the same; keeping the 4 x crop for the rail map beside the 6 x crop for the person map = the batch doubles (1 -> 2, 2 -> 4, 4 -> 8 crops) for the echoes beyond 400 m')


def picture(out, dst, n_each=4):
    """real far persons of 14-17 px and person-free switch places: the 4 x crop and the 6 x crop the segmenter gets, each with its person map and its score
    against the external 5 % level (green = above, red = below); rows: found only at 6 x | found at both | missed at both | person-free place above the level at 6 x"""
    import sr12_study as SS
    import dino16 as S16
    net, C = SS.crop_net(); T, img, free = SS.rg_sets(); T = [t for t in T if t['stem'][:2] not in HELD_REC]; L = load(os.path.join(HERE, 'far18_x.json'))['levels']['0.05']; E = {4: sr12.Enhancer('bilinear'), 6: sr12.Enhancer('bilinear_x6')}
    def look(im, fp, Z):
        o = {}
        for z, e in E.items():
            c = e.crop([(im, fp, Z)]); m = e.back(net([c])[0], Z)[0]; o[z] = (c, m, sr12.score(m, C.HK / Z, 3.0, 3.0)[0])
        return o
    G = collections.defaultdict(list)
    for t in T:
        for b in t['boxes']:
            h = b['box'][3] - b['box'][1]
            if b['cls'] != 'person' or b.get('truncated') or not 14 <= h < 17 or (b['box'][2] - b['box'][0]) >= h: continue
            fp = ((b['box'][0] + b['box'][2]) / 2.0, float(b['box'][3])); Z = C.HK / h; o = look(img(t['stem']), fp, Z); a, b6 = o[4][2] > L['4']['s'], o[6][2] > L['6']['s']
            k = 'person: found only at 6 x' if b6 and not a else 'person: found at both' if a and b6 else 'person: missed at both' if not a and not b6 else 'person: found only at 4 x'
            if len(G[k]) < n_each: G[k].append((f"{t['stem']} {h:.0f} px", o))
        if all(len(G[k]) >= n_each for k in ('person: found only at 6 x', 'person: found at both', 'person: missed at both')): break
    A_DIR = os.path.expanduser(os.environ.get('D18_A', '~/harness_dino/out_v3'))
    for pn in ('x_rg54_A', 'x_rg13_A', 'x_rg11_A'):
        pk = package(pn); g = pk['geometry']; U = {q['i']: q['uc'] for q in np.load(os.path.join(A_DIR, f'a_{pn}.npz'), allow_pickle=True)['frames']}
        for f in pk['frames'][::6]:
            if f['i'] not in U or len(G['person-free place, above the level at 6 x']) >= n_each: continue
            im = cv2.imread(f['img']); im = cv2.resize(im, (1280, 720)) if im.shape[1] != 1280 else im
            for Z in (420.0, 500.0, 580.0):
                v = g['V_H'] + g['F_FOOT'] / Z; o = look(im, (float(U[f['i']][int(v)]), float(v)), Z)
                if o[6][2] > L['6']['s'] and len(G['person-free place, above the level at 6 x']) < n_each: G['person-free place, above the level at 6 x'].append((f"{pn} picture {f['i']} at {Z:.0f} m ({S16.zone(pn, pk, f, Z)})", o))
    rows = []
    for k in ('person: found only at 6 x', 'person: found at both', 'person: missed at both', 'person: found only at 4 x', 'person-free place, above the level at 6 x'):
        for lab, o in G[k]:
            tiles = []
            for z in (4, 6):
                c, m, sc = o[z]; hm = cv2.applyColorMap(np.clip(cv2.resize(m, (192, 192), interpolation=cv2.INTER_NEAREST) / max(2 * L[str(z)]['s'], 1e-6) * 255, 0, 255).astype(np.uint8), cv2.COLORMAP_INFERNO); cc = cv2.resize(c, (192, 192), interpolation=cv2.INTER_AREA)
                cv2.putText(cc, f'{z} x', (4, 14), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 255), 1, cv2.LINE_AA); cv2.putText(hm, f"s {sc:.4f} {'>' if sc > L[str(z)]['s'] else '<'} {L[str(z)]['s']:.4f}", (4, 14), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 255, 0) if sc > L[str(z)]['s'] else (0, 0, 255), 1, cv2.LINE_AA); tiles += [cc, hm]
            r = np.pad(np.concatenate(tiles, 1), ((16, 2), (0, 6), (0, 0))); cv2.putText(r, f'{k}: {lab}'[:110], (3, 12), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (120, 255, 255), 1, cv2.LINE_AA); rows.append(r)
    rows += [np.zeros_like(rows[0])] * (-len(rows) % 2); cv2.imwrite(dst, np.concatenate([np.concatenate(rows[k::2], 0) for k in range(2)], 1), [cv2.IMWRITE_JPEG_QUALITY, 90]); print({k: len(v) for k, v in G.items()})


# ---------------------------------------------------------------- in a running variant
def install(V, zoom=6, levels=None, false_rate='0.05', rail4=True, scale=True):
    """the far crop's second look at `zoom` x for the echoes beyond sr12.ZOOM_MIN_Z (crop25 reads 96 x 96 source pixels at 4 x; here 64 at 6 x, 48 at 8 x,
    put back into the 96 x 96 map), the person score read at the level of far18_x.json for that enlargement (external data, fixed false rate) instead
    of far25.json's; rail4: the 4 x crop is passed too and ITS rail map is kept for whoever reads it (variants/switch10.py, the all-objects line).
    scale: the level is applied by multiplying the enlarged crop's person map by far25's level / the new level, so that EVERY reader of the map
    that compares a box mean with far25's level (crop25.evidence, order9 / order11, the all-objects line's far bodies) reads the new level
    without knowing of it; scale=False patches crop25.evidence only."""
    import crop25 as C
    assert (C.N, C.SC, C.FX, C.FY) == (sr12.N, sr12.SC, sr12.FX, sr12.FY)
    if getattr(C.FarCrop, '_far18', None): return
    L = load(levels if os.path.isabs(levels or '') else os.path.join(HERE, levels or 'far18_x.json'))['levels'][false_rate][str(zoom)]; enh = sr12.Enhancer(f'bilinear_x{zoom}') if zoom != sr12.SC else None; orig = C.FarCrop.__call__; ev0 = C.FarCrop.evidence

    class Net:
        def __init__(s, inner, far): s.inner, s.far = inner, far
        def __getattr__(s, k): return getattr(s.inner, k)

        def __call__(s, crops):
            image, view, objs = s.far._far18_ctx; near = sorted((o for o in objs if o['confirmed'] and C.Z_MIN <= o['z_cam'] <= C.Z_MAX), key=lambda o: o['z_cam'])[:C.MAX_TRACKS]; assert len(near) == len(crops)
            far = [k for k, o in enumerate(near) if o['z_cam'] >= sr12.ZOOM_MIN_Z]; out = np.array(s.inner(crops), copy=True); keep = {a: list(getattr(s.inner, a)) for a in ('rail10', 'per10', 'obj10') if getattr(s.inner, a, None) is not None}
            if far and zoom == sr12.SC and scale:                                          # no larger crop, only the external level for the echoes beyond 400 m
                for k in far: out[k] = out[k] * (s.far.T['stack' if C.STACK else 'single']['threshold'] / L['s'])
            elif far:                                                                      # a second pass for the echoes beyond 400 m: the same place at `zoom` x; its person (and any-object) map replaces the 4 x one, the 4 x rail map stays
                zc = []
                for k in far: v = view.row_of(near[k]['z_cam']); zc.append(enh.crop([(image, (view.centre_at(v)[0], v), near[k]['z_cam'])]))
                zm = s.inner(zc)
                for j, k in enumerate(far):
                    out[k] = enh.back(np.asarray(zm[j]), near[k]['z_cam']) * (s.far.T['stack' if C.STACK else 'single']['threshold'] / L['s'] if scale else 1.0)
                    for a in ('per10', 'obj10'):
                        if a in keep and getattr(s.inner, a, None) is not None and getattr(s.inner, a)[j] is not None: keep[a][k] = enh.back(np.asarray(getattr(s.inner, a)[j]), near[k]['z_cam'])
                    if not rail4 and 'rail10' in keep: keep['rail10'][k] = enh.back(np.asarray(s.inner.rail10[j]), near[k]['z_cam'])
                for a, v_ in keep.items(): setattr(s.inner, a, v_)
            return out

    def call(self, image, view, objs, odo, t_exp, persons):
        self._far18_ctx = (image, view, objs)
        if not isinstance(self.net, Net): self.net = Net(self.net, self)
        return orig(self, image, view, objs, odo, t_exp, persons)

    def evidence(self, tid, Z, view):
        e = ev0(self, tid, Z, view)
        if Z >= sr12.ZOOM_MIN_Z and not scale:
            T = self.T['stack' if C.STACK else 'single']; k = next((i for i, hi in enumerate(T['bin_hi']) if Z < hi), len(T['bin_hi']) - 1); e['term'] = T['term'][k] if e['score'] > L['s'] else 0.0
        return e
    C.FarCrop.__call__ = call; C.FarCrop.evidence = evidence; C.FarCrop._far18 = zoom


if __name__ == '__main__':
    mode, out = sys.argv[1], os.path.expanduser(sys.argv[2]); os.makedirs(out, exist_ok=True)
    if mode == 'run': run(out)
    elif mode == 'table': table(out, sys.argv[3] if len(sys.argv) > 3 else None)
    elif mode == 'time': timing(out)
    elif mode == 'picture': picture(out, sys.argv[3])
