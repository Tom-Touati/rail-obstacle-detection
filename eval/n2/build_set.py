"""N2 crop set. CPU, one core. python eval/n2/build_set.py --osdar DIR --rg DIR --out n2_set.pkl
One sample = up to 5 aligned patches (index 0 = decision frame, then older) of 160 x 160 source px at the target scale, true foot point at about (80, 110) minus the placement error."""
import argparse, collections, json, math, os, pickle, sys
import cv2
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import labels_n2 as L  # noqa: E402
SIZES = (45, 30, 20, 14, 10); NP, FX, FY = 160, 80, 110; HK = 4655.0 * 1.7
PLACE_SD = (1.0, 2.0); ALIGN_SD = 0.2; NOISE, BLUR, JPEGQ = 1.5, 0.5, 95
SPLIT_O = {'3': 'train', '14': 'train', '16': 'train', '7': 'dev', '18': 'dev', '1': 'check', '9': 'check', '13': 'check', '15': 'check', '19': 'check', '20': 'check'}
RGP = {}
for pl, ids in (('yard', list(range(6, 17)) + list(range(38, 43)) + [49, 50, 51, 52, 56, 58, 59]), ('crossing', list(range(0, 6)) + list(range(17, 21)) + list(range(31, 38)) + [53]), ('moving', [54, 57]), ('container', list(range(21, 31)) + [55, 60]), ('curve', list(range(43, 49)))):
    for i in ids:
        RGP[i] = pl
SPLIT_R = dict(yard='train', crossing='dev', moving='dev', container='check', curve='check')
ROW, HPX = [200, 237, 262, 300, 362, 412, 512, 562, 612], [12, 36, 55, 95, 152, 180, 243, 279, 310]      # RailGoerl24: median height of standing persons by foot row
rg_hp = lambda v: float(np.interp(v, ROW, HPX))
CENTRE = dict(yard=645, crossing=644, container=642, curve=632)
CLS = {'catenary_pole': 'pole', 'signal_pole': 'pole', 'buffer_stop': 'low', 'road_vehicle': 'vehicle', 'person': 'person'}


def low_image(img, r, jit, rng):
    W, H = int(round(1280 / r)), int(round(720 / r)); rx, ry = 1280 / W, 720 / H
    low = cv2.resize(cv2.warpAffine(img, np.float64([[1, 0, jit[0] * rx], [0, 1, jit[1] * ry]]), (1280, 720), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE), (W, H), interpolation=cv2.INTER_AREA)
    x = cv2.GaussianBlur(low.astype(np.float32), (0, 0), BLUR) + rng.normal(0, NOISE, low.shape)
    return cv2.imdecode(cv2.imencode('.jpg', np.clip(x, 0, 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, JPEGQ])[1], 1), (rx, ry)


def patch(img, foot, hp_full, hp, off, rng):
    """shrink so that 1.7 m = hp px; cut NP x NP with the (wrong by off) place at (FX, FY); mirrored border"""
    jit = rng.uniform(-.5, .5, 2); low, (rx, ry) = low_image(img, hp_full / hp, jit, rng)
    f = np.array([(foot[0] + .5) / rx - .5 + jit[0], (foot[1] + .5) / ry - .5 + jit[1]]); c = f - off
    return cv2.warpAffine(low, np.float64([[1, 0, FX - c[0]], [0, 1, FY - c[1]]]), (NP, NP), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)


def near_person(f, foot, hp):
    return any(x['box'][0] < foot[0] + 1.1 * hp and x['box'][2] > foot[0] - 1.1 * hp and x['box'][3] > foot[1] - hp and x['box'][1] < foot[1] + .3 * hp for x in f.get('boxes2d', f.get('boxes', [])) if x.get('type', x.get('cls')) == 'person')


def track_back(ims, foot, hp):
    """foot point in older frames by normalised correlation of the object patch (hand labels)"""
    g = [cv2.cvtColor(i, cv2.COLOR_BGR2GRAY) for i in ims]; out = [np.array(foot, float)]; s = int(np.clip(hp, 24, 90))
    for a, b in zip(g, g[1:]):
        x, y = out[-1]; x0, y0 = int(np.clip(x - s, 0, 1279 - 2 * s)), int(np.clip(y - 1.4 * s, 0, 719 - 2 * s)); T = a[y0:y0 + 2 * s, x0:x0 + 2 * s]
        X0, Y0 = max(0, x0 - 40), max(0, y0 - 25); R = cv2.matchTemplate(b[Y0:y0 + 2 * s + 25, X0:x0 + 2 * s + 40], T, cv2.TM_CCOEFF_NORMED); _, m, _, p = cv2.minMaxLoc(R)
        if m < 0.6:
            break
        out.append(np.array([x + X0 + p[0] - x0, y + Y0 + p[1] - y0]))
    return out


def main():
    ap = argparse.ArgumentParser()
    for k in ('osdar', 'rg', 'out'):
        ap.add_argument('--' + k, required=True)
    a = ap.parse_args(); cv2.setNumThreads(1); rng = np.random.default_rng(2); C = []        # candidates: dict(cls, obj, split, place, src, hp, feet=[(image key, foot)...], tag)
    cache = collections.OrderedDict()

    def img(key):
        if key not in cache:
            while len(cache) > 14:
                cache.popitem(last=False)
            cache[key] = cv2.imread(key)
        return cache[key]
    # ---------- OSDaR23 ----------
    for seq in sorted(os.listdir(a.osdar)):
        if seq == 'ALLSEG' or not os.path.isdir(os.path.join(a.osdar, seq)):
            continue
        t = json.load(open(os.path.join(a.osdar, seq, 'truth.json'), encoding='utf-8')); F = t['frames']; sid = seq.split('_')[0]; sp = SPLIT_O[sid]; key = lambda i: os.path.join(a.osdar, seq, 'frames', F[i]['frame'])
        base = dict(split=sp, place='osdar' + sid, src='osdar'); skip = L.OSDAR_SKIP.get(seq, []); last = len(F) - 1; seen = {}
        for i, f in enumerate(F):
            X = {o['id']: o.get('X') for o in f['objects']}
            for b in f['boxes2d']:
                if b['type'] in CLS and not (b['id'] in skip or '*' in skip and b['type'] != 'person'):
                    x0, y0, x1, y1 = b['box']; h = y1 - y0
                    ok = not (b['type'] != 'person' and near_person(f, ((x0 + x1) / 2, y1), HK / X[b['id']] if X.get(b['id']) else h)) and y1 < 715 and 8 < (x0 + x1) / 2 < 1270 and (b['occlusion'] in ('0-25 %', '25-50 %') or b['type'] != 'person' and b['occlusion'] == '50-75 %')
                    hp = h if b['type'] == 'person' and b['pose'] == 'upright' else HK / X[b['id']] if X.get(b['id']) else None
                    seen.setdefault(b['id'], {})[i] = (ok and hp is not None and not (b['type'] == 'person' and b['clipped']), ((x0 + x1) / 2, y1), hp, b)
        for oid, d in seen.items():
            idx = sorted(i for i in d if d[i][0])
            for i in sorted({idx[-1], idx[len(idx) // 2]}) if idx else []:
                b = d[i][3]; feet = []
                for j in range(i, max(-1, i - 5), -1):
                    if j not in d:
                        break
                    feet.append((key(j), d[j][1]))
                C.append(dict(base, cls=CLS[b['type']], obj=f'{seq}/{oid}', hp=d[i][2], feet=feet, tag=b['pose'] or '', box=b['box']))
        for r in L.OSDAR.get(seq, []):
            x0, y0, x1, y1 = [v / 1.5 for v in r[2:6]]; foot = ((x0 + x1) / 2, L.OSDAR_TOP + y1)
            if near_person(F[last], foot, r[6]):
                print('person next to', seq, r[1]); continue
            tr = track_back([cv2.imread(key(j)) for j in range(last, max(-1, last - 5), -1)], foot, r[6])
            C.append(dict(base, cls=r[0], obj=f'{seq}/{r[1]}', hp=float(r[6]), feet=[(key(last - k), tuple(p)) for k, p in enumerate(tr)], tag='hand', box=[x0, L.OSDAR_TOP + y0, x1, L.OSDAR_TOP + y1]))
        # nothing
        boxes = lambda i: [b['box'] for b in F[i]['boxes2d']] + ([[v / 1.5 + (L.OSDAR_TOP if k % 2 else 0) for k, v in enumerate(r[2:6])] for r in L.OSDAR.get(seq, [])] if i == last else [])
        ci = last if F[last]['ego_centre'] else next((i for i in range(last, -1, -1) if F[i]['ego_centre']), None)
        if ci is not None:
            ec = np.array(F[ci]['ego_centre']); k = np.polyfit(ec[-8:, 0], ec[-8:, 1], 1); n = 0; Xmax = min(168.0, max(60.0, ec[-1, 0] * 1.5))
            for X in np.exp(np.linspace(math.log(42), math.log(Xmax), 10)):
                for side in (0.0, rng.choice([-1, 1]) * rng.uniform(2.4, 3.2)):
                    Y = (float(np.interp(X, ec[:, 0], ec[:, 1])) if X <= ec[-1, 0] else float(np.polyval(k, X))) - side; foot = (670.3 - 4655 * Y / X, 355.3 + 4655 * t['cam_h_m'] / X); hp = HK / X; n += bool(side)
                    if not 15 < foot[0] < 1265 or foot[1] > 712 or (side and n % 2) or any(x0 < foot[0] + 1.2 * hp and x1 > foot[0] - 1.2 * hp and y0 < foot[1] + .4 * hp and y1 > foot[1] - 1.1 * hp for x0, y0, x1, y1 in boxes(ci)):
                        continue
                    C.append(dict(base, cls='nothing', obj=f'{seq}/clear{X:.0f}/{side:.0f}', hp=hp, feet=[(key(j), foot) for j in range(ci, max(-1, ci - 5), -1)], tag='beside' if side else 'track', box=None))
    # ---------- RailGoerl24 ----------
    T = json.load(open(os.path.join(a.rg, 'truth.json'), encoding='utf-8')); by = collections.defaultdict(list)
    for f in T:
        by[int(f['stem'][:2])].append(f)
    pos = {f['stem']: (int(f['stem'][:2]), i) for k in by for i, f in enumerate(by[k])}; rk = lambda s: os.path.join(a.rg, 'frames', s + '.jpg'); moving = {11, 12, 13, 14, 54, 55, 57, 59}
    want = dict(yard=110, crossing=45, container=45, curve=12); pool = collections.defaultdict(list)
    for rid, fs in by.items():
        pl = RGP[rid]
        for i, f in enumerate(fs):
            for b in f['boxes']:
                x0, y0, x1, y1 = b['box']; h = y1 - y0; pose = 'lying' if 'lying' in f['tags'] or rid == 42 else 'crouching' if 'crouching' in f['tags'] else 'upright'
                if rid == 55 or b['cls'] != 'person' or b['truncated'] or y1 > 700 or x0 < 5 or x1 > 1275:
                    continue
                hp = rg_hp(y1) if pose != 'upright' else h
                if 25 <= hp <= 200 and (pose != 'upright' or 1.7 < h / (x1 - x0) < 5) and (pose != 'upright' or 'children' in f['tags'] or h > .6 * rg_hp(y1)):
                    pool[pl].append((rid, i, b, hp, pose))
    for pl, n in want.items():                                               # spread over recordings, heights and time
        P = pool[pl]; recs = sorted({p[0] for p in P}); got = 0; order = {r: list(rng.permutation([k for k, p in enumerate(P) if p[0] == r])) for r in recs}
        while got < n and any(order.values()):
            for r in recs:
                if not order[r] or got >= n:
                    continue
                cand = order[r][:6]; big = rng.uniform() < .75; k = max(cand, key=lambda q: P[q][3]) if big else cand[0]; order[r].remove(k); rid, i, b, hp, pose = P[k]
                box = b['box']; feet = [(rk(by[rid][i]['stem']), ((box[0] + box[2]) / 2, box[3]))]; cur = box
                for j in range(i - 1, max(-1, i - 5), -1):
                    iou = lambda q: max(0, min(cur[2], q[2]) - max(cur[0], q[0])) * max(0, min(cur[3], q[3]) - max(cur[1], q[1])) / ((cur[2] - cur[0]) * (cur[3] - cur[1]))
                    m = max((x['box'] for x in by[rid][j]['boxes'] if x['cls'] == 'person'), key=iou, default=None)
                    if m is None or iou(m) < .5:
                        break
                    feet.append((rk(by[rid][j]['stem']), ((m[0] + m[2]) / 2, m[3]))); cur = m
                C.append(dict(split=SPLIT_R[pl], place='rg_' + pl, src='rg', cls='person', obj=f'rg{rid:02d}/{by[rid][i]["stem"][3:]}/{box[0]:.0f}', hp=hp, feet=feet, tag=pose, box=box)); got += 1
    def clear(rr, ii, pl, B, sides, n):
        for v in rng.uniform(262, 420, n):
            hp = rg_hp(v)
            for side in sides:
                side = side and rng.choice([-1, 1]) * rng.uniform(1.9, 2.4); u = CENTRE[pl] + side * hp / 1.7; AB = B + [x['box'] for x in by[rr][ii]['boxes']]
                if not any(x0 < u + 1.2 * hp and x1 > u - 1.2 * hp and y0 < v + .4 * hp and y1 > v - 1.1 * hp for x0, y0, x1, y1 in AB):
                    C.append(dict(split=SPLIT_R[pl], place='rg_' + pl, src='rg', cls='nothing', obj=f'rg_{pl}/{rr:02d}/{ii}/clear{v:.0f}/{side:.0f}', hp=hp, feet=[(rk(by[rr][j]['stem']), (u, v)) for j in range(ii, max(-1, ii - (1 if rr in moving else 5)), -1)
                                  if not near_person(by[rr][j], (u, v), hp)], tag='beside' if side else 'track', box=None))
    stat = {'17_00000690': ['02_00002370', '36_00000960'], '23_00000480': ['28_00000780', '60_00000990'], '46_00001080': ['48_00000780'], '38_00000990': ['41_00000270']}
    for stem, rs in L.RG.items():
        rid, i = pos[stem]; pl = RGP[rid]; B = [[v / 1.5 + (L.RG_TOP if k % 2 else 0) for k, v in enumerate(r[2:6])] for r in rs]
        for r, box in zip(rs, B):
            foot = ((box[0] + box[2]) / 2, box[3]); hp = rg_hp(box[3]); views = [(rid, i)] + [pos[s] for s in stat.get(stem, []) if s in pos]
            if r[1].startswith('crossing_sign') or hp < 10.5 or hp > 215:
                if hp < 10.5 or hp > 215:
                    continue
            for q, (rr, ii) in enumerate(views):
                if any(x['box'][0] < foot[0] + 1.5 * hp and x['box'][2] > foot[0] - 1.5 * hp and x['box'][3] > foot[1] - 1.2 * hp and x['box'][1] < foot[1] + .5 * hp for x in by[rr][ii]['boxes'] if x['cls'] == 'person'):
                    continue
                n = 1 if rid in moving else 5
                C.append(dict(split=SPLIT_R[pl], place='rg_' + pl, src='rg', cls=r[0], obj=f'rg_{pl}/{stem[:2]}/{r[1]}' if rid in moving else f'rg_{pl}/{r[1]}', hp=min(hp, 200), feet=[(rk(by[rr][j]['stem']), foot) for j in range(ii, max(-1, ii - n), -1)], tag='hand', box=box))
        if pl in CENTRE:
            for (rr, ii) in [(rid, i)] + [pos[s] for s in stat.get(stem, []) if s in pos]:
                clear(rr, ii, pl, B, (0.0, 1.0), 4)
    for rid in by:
        if RGP[rid] in CENTRE and rid not in moving and rid != 42:
            for ii in rng.choice(len(by[rid]), 2 if RGP[rid] != 'curve' else 4):
                clear(rid, int(ii), RGP[rid], [], (0.0,), 3)
    print('candidates', collections.Counter((c['split'], c['cls']) for c in C)); print('objects', collections.Counter((c['split'], c['cls']) for c in {c['obj']: c for c in C}.values()))
    S = []
    for ci, c in enumerate(sorted(C, key=lambda c: c['feet'][0][0])):
        for hp in SIZES:
            if not 1.05 * hp <= c['hp'] <= 205:
                continue
            off = np.array([rng.normal(0, PLACE_SD[0]), rng.normal(0, PLACE_SD[1])]); P_ = [patch(img(k), f, c['hp'], hp, off + (rng.normal(0, ALIGN_SD, 2) if n else 0), rng) for n, (k, f) in enumerate(c['feet'])]
            S.append(dict({k: v for k, v in c.items() if k != 'feet'}, size=hp, shrink=c['hp'] / hp, off=off, patches=np.stack(P_), frame=os.path.basename(c['feet'][0][0])))
    pickle.dump(S, open(a.out, 'wb')); n = collections.Counter((s['split'], s['cls'], s['size']) for s in S); print(len(S), 'samples,', sum(len(s['patches']) for s in S), 'patches')
    for sp in ('train', 'dev', 'check'):
        for c in ('person', 'pole', 'low', 'vehicle', 'nothing'):
            print(sp, c, {z: n[(sp, c, z)] for z in SIZES}, 'objects', len({s['obj'] for s in S if s['split'] == sp and s['cls'] == c}), 'median scale', round(float(np.median([s['hp'] for s in S if s['split'] == sp and s['cls'] == c] or [0]))))


if __name__ == '__main__':
    main()
