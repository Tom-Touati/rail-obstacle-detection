"""N20: rail part of TRAIN (RailGoerl24 yard, OSDaR23 sequences 3 / 14 / 16, clear ride background of frames 0-449) and the cut-out pastes on it. CPU, up to 4 processes.
    python rail_build.py --rg D --osdar D --ride D --seg D --cuts coco_cuts.pkl --out rail --scale 1.0 --workers 3"""
import argparse, collections, json, os, pickle
from multiprocessing import Pool
import cv2
import numpy as np
from common import HK, RGP, SPLIT_R, SPLIT_O, HELD, CENTRE, TILT, BADTAG, RIDE, rg_hp, rg_flag
import labels_n2 as L
import render as R
G = {}


def full(r, top):
    return [v / 1.5 + (top if k % 2 else 0) for k, v in enumerate(r[2:6])]


def grabcut(img, box):
    """N2's cut-out of a hand-labelled object"""
    x0, y0, x1, y1 = [int(round(v)) for v in box]; m = int(max(8, .5 * max(x1 - x0, y1 - y0))); X0, Y0, X1, Y1 = max(0, x0 - m), max(0, y0 - m), min(img.shape[1], x1 + m), min(img.shape[0], y1 + m); s = 4 if y1 - y0 < 60 else 2
    c = cv2.resize(img[Y0:Y1, X0:X1], None, fx=s, fy=s, interpolation=cv2.INTER_CUBIC); r = (max(1, (x0 - X0) * s - 2), max(1, (y0 - Y0) * s - 2), min(c.shape[1] - 2, (x1 - x0) * s + 4), min(c.shape[0] - 2, (y1 - y0) * s + 4)); g = np.zeros(c.shape[:2], np.uint8)
    cv2.grabCut(c, g, r, np.zeros((1, 65)), np.zeros((1, 65)), 6, cv2.GC_INIT_WITH_RECT); a = ((g == 1) | (g == 3)).astype(np.uint8); a = cv2.morphologyEx(a, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8)); n, lab, st, _ = cv2.connectedComponentsWithStats(a)
    if n < 2:
        return None
    k = 1 + int(np.argmax(st[1:, 4])); x, y, w, h, q = st[k]; return (c[y:y + h, x:x + w].copy(), (lab[y:y + h, x:x + w] == k).astype(np.uint8), h / s) if q > .2 * r[2] * r[3] else None


def init(g):
    cv2.setNumThreads(1); G.update(g)


def work(q):
    """one picture, many patches. q = (path, native annotation boxes with flags, list of requests, seed); request = dict(kind, foot, hpf, cut?, place, src, ...)"""
    path, B, req, seed = q; img = cv2.imread(path); rng = np.random.RandomState(seed); out = []
    for r in req:
        hi = min(25.5, r['hpf'] / 1.05)
        if r['src'] == 'ride':                                             # the ride is used at its own scale
            hp, s = r['hpf'], 1.0
        else:
            if hi < 8:
                continue
            hp = float(np.exp(rng.uniform(np.log(8), np.log(hi)))); s = r['hpf'] / hp
        cut = r.get('cut'); centred = r['kind'] != 'none' or cut == 'blob'; o = R.offs(hp, rng) if centred else np.zeros(2); low, M = R.region(img, np.asarray(r['foot']) + o * s, s, rng); rows = R.move(M, B); m = dict(kind=r['kind'], src=r['src'], place=r['place'], paste=cut is not None, where=r.get('where', ''), cat=r.get('cat', ''))
        if cut is not None:
            f = np.array([M[0, 0] * r['foot'][0] + M[0, 2], M[1, 1] * r['foot'][1] + M[1, 2]]); pool = G['person' if r['kind'] == 'person' else 'object']
            if cut == 'blob':
                t = G['tex'][rng.randint(len(G['tex']))]; c = R.blob(t, rng); h = hp * rng.uniform(.35, 1.2)
            else:
                name, c, hm = pool[rng.randint(len(pool))]; h = hp * (rng.uniform(.88, 1.1) if r['kind'] == 'person' else hm / 1.7 * rng.uniform(.85, 1.15) if hm else rng.uniform(.3, 1.3)); m['cat'] = name
            h = min(h, c[1].shape[0]); low = R.paste(low, c, f, h, rng)
            if cut != 'blob':
                rows = [(f[0], f[1], h, h * c[1].shape[1] / c[1].shape[0], 1 if r['kind'] == 'person' else 3)] + [x for x in rows if abs(x[0] - f[0]) > 2 or abs(x[1] - f[1]) > 2]
        p, rr = R.finish(low, rows, rng); out.append((p, hp, rr, m))
    return out


def main():
    ap = argparse.ArgumentParser()
    for k in ('rg', 'osdar', 'ride', 'seg', 'cuts', 'out'):
        ap.add_argument('--' + k, required=True)
    ap.add_argument('--scale', type=float, default=1.0); ap.add_argument('--workers', type=int, default=3); ap.add_argument('--seed', type=int, default=24); a = ap.parse_args(); cv2.setNumThreads(1); rng = np.random.RandomState(a.seed); N = lambda n: int(n * a.scale)
    import paste_real as PR
    from PIL import Image
    T = json.load(open(os.path.join(a.rg, 'truth.json'), encoding='utf-8')); by = collections.defaultdict(list); rk = lambda s: os.path.join(a.rg, 'frames', s + '.jpg'); req = collections.defaultdict(list); box = {}
    for f in T:
        c = int(f['stem'][:2])
        if SPLIT_R[RGP[c]] == 'train' and c not in HELD:
            by[c].append(f); box[rk(f['stem'])] = [b['box'] + [rg_flag(b, f['tags'])] for b in f['boxes']]
    # ---- cut-outs: RailGoerl24 yard persons, N2's TRAIN objects, COCO persons and objects ----
    P = [(f, b) for c in by for f in by[c] for b in f['boxes'] if rg_flag(b, f['tags']) == 1 and 60 <= b['box'][3] - b['box'][1] <= 200]; pers, objs = [], []; per = collections.Counter()
    for i in rng.permutation(len(P)):
        f, b = P[i]; c = f['stem'][:2]
        if per[c] >= 25 or len(pers) >= 160:
            continue
        lab = np.array(Image.open(os.path.join(a.rg, 'seg', 'labels', f['stem'] + '.png'))); ct = PR.make_cut(cv2.imread(rk(f['stem'])), lab, b['box'])
        if ct is not None and ct[1].shape[0] > .85 * (b['box'][3] - b['box'][1]) and ct[1].mean() > .35:
            pers.append((f'rg{c}', ct, 1.7)); per[c] += 1
    stems = {f['stem']: f for c in by for f in by[c]}; OB = []
    for stem, recs in L.RG.items():
        if int(stem[:2]) in by and stem in stems:
            img = cv2.imread(rk(stem))
            for r in recs:
                b = full(r, L.RG_TOP); h = rg_hp(b[3]); OB.append((rk(stem), b, h, r[0], f'{stem[:2]}_{r[1]}', 'rg'))
                if r[0] in ('pole', 'low') and b[3] - b[1] > 18 and not r[1].startswith(('gravel', 'sand', 'stones', 'crossing')):
                    c = grabcut(img, b); objs += [(r[1], c[:2], c[2] / h * 1.7)] * 3 if c else []
    for seq, recs in L.OSDAR.items():
        if SPLIT_O[seq.split('_')[0]] == 'train':
            t = json.load(open(os.path.join(a.osdar, seq, 'truth.json'), encoding='utf-8')); p = os.path.join(a.osdar, seq, 'frames', t['frames'][-1]['frame']); img = cv2.imread(p)
            for r in recs:
                b = full(r, L.OSDAR_TOP); OB.append((p, b, r[6], r[0], f'{seq[:2]}_{r[1]}', 'osdar')); c = grabcut(img, b) if r[0] != 'vehicle' else None; objs += [(r[1], c[:2], c[2] / r[6] * 1.7)] * 3 if c else []
    Q = pickle.load(open(a.cuts, 'rb')); ncut = (len(pers), len(objs) // 3)
    for nm, cid, c in Q['cuts']:
        if int(cid) % 10 and min(c[1].shape) >= 8:
            (pers if nm == 'person' else objs).append((nm, c, 1.7 if nm == 'person' else None))
    g = dict(person=pers, object=objs, tex=Q['tex']); print('cut-outs: rail persons, rail objects', ncut, 'with COCO', len(pers), len(objs), flush=True)
    # ---- RailGoerl24 yard ----
    cl = [c for c in by if any(rg_flag(b, f['tags']) == 1 for f in by[c] for b in f['boxes'])]
    for k in range(N(9000)):
        c = cl[k % len(cl)]; f = by[c][rng.randint(len(by[c]))]; bs = [b for b in f['boxes'] if rg_flag(b, f['tags']) == 1 and b['box'][3] - b['box'][1] >= 9 and b['box'][3] - b['box'][1] < 330]
        if bs:
            b = bs[rng.randint(len(bs))]['box']; req[rk(f['stem'])].append(dict(kind='person', foot=((b[0] + b[2]) / 2, b[3]), hpf=(b[3] - b[1]) * rng.uniform(.93, 1.1), src='rg', place=f'rg{c:02d}'))
    tr = [c for c in by if c not in TILT]
    def rg_place(on):
        c = (tr if on else list(by))[rng.randint(len(tr if on else by))]; f = by[c][rng.randint(len(by[c]))]; v = rng.uniform(255, 430) if on else rng.uniform(215, 470); h = rg_hp(v); return c, f, (CENTRE['yard'] + rng.uniform(-.4, .4) * h if on else rng.uniform(60, 1220), v), h
    for k in range(N(6500)):
        on = k % 5 < 2; c, f, ft, h = rg_place(on); req[rk(f['stem'])].append(dict(kind='none', foot=ft, hpf=h, src='rg', place=f'rg{c:02d}', where='track' if on else ''))
    for k in range(N(7000)):                                              # pastes, 60 % on the track: persons, objects and empty texture in the same way
        on = k % 5 < 3; c, f, ft, h = rg_place(on); kind, cut = [('person', 'cut'), ('object', 'cut'), ('none', 'blob'), ('person', 'cut'), ('object', 'cut')][rng.randint(5)]
        if not any(b['box'][0] < ft[0] + .5 * h and b['box'][2] > ft[0] - .5 * h and b['box'][1] < ft[1] and b['box'][3] > ft[1] - h for b in f['boxes']):
            req[rk(f['stem'])].append(dict(kind=kind, cut=cut, foot=ft, hpf=h, src='rg', place=f'rg{c:02d}', where='track' if on else ''))
    for k in range(N(2500)):                                              # hand-labelled real objects
        p, b, h, cls, nm, src = OB[rng.randint(len(OB))]; req[p].append(dict(kind='object', foot=((b[0] + b[2]) / 2, b[3]), hpf=min(h, 330) * rng.uniform(.93, 1.08), src=src, place=nm[:2], cat=cls)); box.setdefault(p, [])
    for p, b, h, cls, nm, src in OB:
        box.setdefault(p, []).append(list(b) + [3])
    # ---- OSDaR23 ----
    for seq in sorted(os.listdir(a.osdar)):
        s = seq.split('_')[0]
        if s not in SPLIT_O or SPLIT_O[s] != 'train':
            continue
        t = json.load(open(os.path.join(a.osdar, seq, 'truth.json'), encoding='utf-8')); fr = t['frames']; path = lambda i: os.path.join(a.osdar, seq, 'frames', fr[i]['frame'])
        for i, f in enumerate(fr):
            box[path(i)] = [x for x in box.get(path(i), [])] + [b['box'] + [(1 if b['pose'] == 'upright' and b['occlusion'] in ('0-25 %', '25-50 %') and not b['clipped'] else 2) if b['type'] == 'person' else 3] for b in f['boxes2d'] if b['type'] not in ('flame', 'switch', 'track', 'smoke')]
            for b in f['boxes2d']:
                x0, y0, x1, y1 = b['box']
                if b['type'] == 'person' and b['pose'] == 'upright' and b['occlusion'] in ('0-25 %', '25-50 %') and not b['clipped']:
                    for _ in range(N(8)):
                        req[path(i)].append(dict(kind='person', foot=((x0 + x1) / 2, y1), hpf=(y1 - y0) * rng.uniform(.93, 1.1), src='osdar', place=s))
            ec = f['ego_centre']
            if not ec:
                continue
            ec = np.array(ec); k1 = np.polyfit(ec[-8:, 0], ec[-8:, 1], 1)
            for k in range(N(150)):
                X = float(np.exp(rng.uniform(np.log(42), np.log(190)))); Y = float(np.interp(X, ec[:, 0], ec[:, 1])) if X <= ec[-1, 0] else float(np.polyval(k1, X)); on = k % 5 < 3; Y += 0 if on else rng.uniform(-12, 12); ft = (670.3 - 4655 * Y / X, 355.3 + 4655 * t['cam_h_m'] / X); h = HK / X
                if not 20 < ft[0] < 1260 or ft[1] > 712 or any(b['type'] in ('person', 'crowd') and b['box'][0] < ft[0] + h and b['box'][2] > ft[0] - h and b['box'][1] < ft[1] + .3 * h and b['box'][3] > ft[1] - 1.1 * h for b in f['boxes2d']):
                    continue
                kind, cut = ('none', None) if k % 2 else [('person', 'cut'), ('object', 'cut'), ('none', 'blob')][rng.randint(3)]; req[path(i)].append(dict(kind=kind, foot=ft, hpf=h, src='osdar', place=s, where='track' if on else '', **({'cut': cut} if cut else {})))
    # ---- ride, clear background only ----
    import build as B6
    ride = B6.Ride(a.ride, a.seg); labs = json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'labels', 'objects.json'), encoding='utf-8'))['objects']; f0, f1, s0, s1 = RIDE['train']; n = 0; views = {}
    fr = [i for i in range(4, f1, 4) if ride.st[i]['v'] >= 1]
    while n < N(6500):
        i = fr[rng.randint(len(fr))]; Z = float(np.exp(rng.uniform(np.log(300), np.log(900)))); od = ride.st[i]['odo']
        if not s0 <= od + Z <= s1:
            continue
        if i not in views:
            rd = lambda k: np.array(Image.open(os.path.join(a.seg, k, ride.st[i]['stem'] + '.png'))); v = B6.FrameView(rd('labels'), rd('rail'), ride.st[i]['vh']); v.labels = v.rail = None; views[i] = v
            ft_ = lambda D, v=v: np.array([v.centre_at(v.row_of(D))[0], v.row_of(D)]); box[ride.path(i)] = []; views[i] = (v, [(o['name'], ft_(o['s_label_m'] - od), o['s_label_m'] - od) for o in labs])
        v, lo = views[i]; row = v.row_of(Z); u = v.centre_at(row)[0] + (1 if rng.randint(2) else -1) * (55 + 1.14 * HK / Z + rng.uniform(0, 330)); hp = HK / Z; half = 48 + .95 * hp + 3       # the whole 96 px patch, moved by the largest offset, must be free of the two persons, the tripod and both switches
        if not 50 < u < 1230 or any(abs(p[0] - u) < (2.5 if 'turnout' in nm else .8) * 4655 / D + 5 + half and row - 81 < p[1] + 8 and row + 38 > p[1] - 1.5 * HK / D - 8 for nm, p, D in lo if D > 5):
            continue
        kind, cut = ('none', None) if n % 13 < 7 else [('person', 'cut'), ('object', 'cut'), ('none', 'blob')][rng.randint(3)]; req[ride.path(i)].append(dict(kind=kind, foot=(u, row), hpf=hp, src='ride', place='ride', where='beside', **({'cut': cut} if cut else {}))); n += 1
    jobs = [(p, box.get(p, []), r, i + 100000 * a.seed) for i, (p, r) in enumerate(sorted(req.items()))]; print('pictures', len(jobs), 'patches asked', sum(len(j[2]) for j in jobs), flush=True); X = []
    with Pool(a.workers, init, (g,)) as Pl:
        for o in Pl.imap_unordered(work, jobs, chunksize=4):
            X += o
    np.savez(a.out + '.npz', x=np.stack([x[0] for x in X]), hp=np.array([x[1] for x in X], np.float32), rows=np.stack([x[2] for x in X])); pickle.dump([x[3] for x in X], open(a.out + '_meta.pkl', 'wb')); print(len(X), sorted(collections.Counter((x[3]['src'], x[3]['kind'], x[3]['paste'], x[3]['where']) for x in X).items()))


if __name__ == '__main__':
    main()
