"""N2 amendment A2: clear ground beside the track (real) and real cut-outs pasted on the track. python build_extra.py --osdar DIR --rg DIR --out n2_extra.pkl --sheet x.jpg"""
import argparse, collections, json, math, os, pickle, sys
import cv2
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import labels_n2 as L  # noqa: E402
from build_set import CENTRE, HK, PLACE_SD, RGP, SIZES, SPLIT_O, SPLIT_R, patch, rg_hp  # noqa: E402
VIEW = {'16_00001080': [10, 15, 16, 49, 50, 51, 56, 58], '38_00000990': [6, 7, 8, 9, 38, 39, 40, 41], '17_00000690': [0, 1, 2, 3, 4, 5, 17, 18, 19, 20, 31, 32, 33, 34, 35, 36, 37], '23_00000480': list(range(21, 31)), '46_00001080': [43, 46, 47, 48]}   # fixed views: the labels of one frame hold for all
NVIEW = {'16_00001080': 24, '38_00000990': 24, '17_00000690': 40, '23_00000480': 50, '46_00001080': 26}
CUTS = [('rg', '16_00001080', n) for n in ('weight_c2', 'bollard')] + [('rg', '52_00000540', n) for n in ('info_cabinet', 'flag', 'lantern')] + [('rg', '11_00000090', n) for n in ('weight_a', 'lantern')] + [('rg', '11_00001710', 'lantern'), ('rg', '14_00000660', 'weight'),
        ('rg', '12_00002640', 'lantern_a'), ('rg', '12_00004170', 'weight_b'), ('rg', '13_00002670', 'lantern'), ('o', '14_signals_station_14.1', 'dwarf_signal'), ('o', '14_signals_station_14.1', 'sign_board'),
        ('rg', '17_00000690', 'bucket'), ('rg', '17_00000690', 'weight_h'), ('rg', '17_00000690', 'buffer_stop'), ('o', '18_vegetation_switch_18.1', 'point_machine'),
        ('rg', '23_00000480', 'weight_a'), ('rg', '23_00000480', 'weight_b'), ('rg', '46_00001080', 'weight_e'), ('o', '15_construction_vehicle_15.1', 'post_a'), ('o', '15_construction_vehicle_15.1', 'post_b'), ('o', '15_construction_vehicle_15.1', 'cabinet'),
        ('o', '13_station_ohlsdorf_13.1', 'cabinet_foot'), ('o', '9_station_ruebenkamp_9.1', 'signal_base'), ('o', '9_station_ruebenkamp_9.1', 'signal_board'), ('o', '1_calibration_1.1', 'board_c')]
NPASTE = dict(train=70, dev=24, check=40); NPERS = 24


def grabcut(img, box):
    x0, y0, x1, y1 = [int(round(v)) for v in box]; m = int(max(8, .5 * max(x1 - x0, y1 - y0))); X0, Y0, X1, Y1 = max(0, x0 - m), max(0, y0 - m), min(img.shape[1], x1 + m), min(img.shape[0], y1 + m); s = 4 if y1 - y0 < 60 else 2
    c = cv2.resize(img[Y0:Y1, X0:X1], None, fx=s, fy=s, interpolation=cv2.INTER_CUBIC); r = (max(1, (x0 - X0) * s - 2), max(1, (y0 - Y0) * s - 2), min(c.shape[1] - 2, (x1 - x0) * s + 4), min(c.shape[0] - 2, (y1 - y0) * s + 4)); g = np.zeros(c.shape[:2], np.uint8)
    cv2.grabCut(c, g, r, np.zeros((1, 65)), np.zeros((1, 65)), 6, cv2.GC_INIT_WITH_RECT); a = ((g == 1) | (g == 3)).astype(np.uint8); a = cv2.morphologyEx(a, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8)); n, lab, st, _ = cv2.connectedComponentsWithStats(a)
    if n < 2:
        return None
    k = 1 + int(np.argmax(st[1:, 4])); x, y, w, h, q = st[k]
    return (c[y:y + h, x:x + w].copy(), (lab[y:y + h, x:x + w] == k).astype(np.uint8), h / s) if q > .2 * r[2] * r[3] else None


def paste(img, cut, foot, h, rng):
    """cut-out (colour, mask) with its foot at `foot`, height h px; exposure moved a third towards the host; soft edge. Shrinking, blur, noise and JPEG follow in patch()."""
    col, m = cut; s = h / m.shape[0]; me = cv2.erode(m, np.ones((3, 3), np.uint8)); me = me if me.sum() > 12 else m; fill = cv2.inpaint(col, (1 - me) * 255, 3, cv2.INPAINT_TELEA)
    if rng.uniform() < .5:
        fill, me = fill[:, ::-1].copy(), me[:, ::-1].copy()
    ox, oy = foot[0] - .5 * m.shape[1] * s, foot[1] - h; x0, y0, x1, y1 = int(ox) - 2, int(oy) - 2, int(ox + m.shape[1] * s) + 3, int(foot[1]) + 3; M = np.float64([[s, 0, ox - x0], [0, s, oy - y0]]); sz = (x1 - x0, y1 - y0); pre = cv2.GaussianBlur(fill, (0, 0), max(.01, .4 / s - .4)) if s < .7 else fill
    c = cv2.warpAffine(pre, M, sz, flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE).astype(np.float32); a = cv2.GaussianBlur(cv2.warpAffine(me.astype(np.float32), M, sz, flags=cv2.INTER_LINEAR), (0, 0), .7)[..., None]; H = img.shape[0]
    if x0 < 0 or y0 < 0 or x1 > 1280 or y1 > H:
        return False
    host = img[y0:y1, x0:x1].astype(np.float32); mc = (c * a).sum((0, 1)) / a.sum(); c = c + (host.mean((0, 1)) - mc) * .33; img[y0:y1, x0:x1] = np.clip(host * (1 - a) + c * a, 0, 255).astype(np.uint8); sh = img[int(foot[1]):int(foot[1]) + 2, x0 + 2:x1 - 2]; sh[:] = (sh * .8).astype(np.uint8); return True


def main():
    ap = argparse.ArgumentParser()
    for k in ('osdar', 'rg', 'out', 'sheet'):
        ap.add_argument('--' + k, required=True)
    a = ap.parse_args(); cv2.setNumThreads(1); rng = np.random.default_rng(22); rk = lambda s: os.path.join(a.rg, 'frames', s + '.jpg'); T = json.load(open(os.path.join(a.rg, 'truth.json'), encoding='utf-8')); by = collections.defaultdict(list); S = []; tiles = []
    for f in T:
        by[int(f['stem'][:2])].append(f)
    full = lambda r, top: [v / 1.5 + (top if k % 2 else 0) for k, v in enumerate(r[2:6])]; hit = lambda B, u, v, hp, up=1.6: any(b[0] < u + 1.2 * hp and b[2] > u - 1.2 * hp and b[1] < v + .4 * hp and b[3] > v - up * hp for b in B)

    def add(img, foot, hpf, only=None, **k):
        for hp in (only or SIZES):
            if 1.05 * hp <= hpf <= 205:
                off = np.array([rng.normal(0, PLACE_SD[0]), rng.normal(0, PLACE_SD[1])]); S.append(dict(k, hp=hpf, size=hp, shrink=hpf / hp, off=off, patches=patch(img, foot, hpf, hp, off, rng)[None], box=None))
    # ---------- beside the track ----------
    for stem, recs in VIEW.items():
        pl = RGP[int(stem[:2])]; B0 = [full(r, L.RG_TOP) for r in L.RG[stem]]; n = t = 0
        while n < NVIEW[stem] and t < 3000:
            t += 1; rid = int(rng.choice(recs)); f = by[rid][rng.integers(len(by[rid]))]; v = rng.uniform(262, 420); hp = rg_hp(v); side = rng.choice([-1, 1]) * rng.uniform(1.9, 4.5); u = CENTRE[pl] + side * hp / 1.7
            if not 40 < u < 1240 or hit(B0, u, v, hp, 1.1) or hit([b['box'] for b in f['boxes']], u, v, hp):
                continue
            n += 1; add(cv2.imread(rk(f['stem'])), (u, v), hp, cls='nothing', obj=f'rgx_{pl}/{rid:02d}/{f["stem"][3:]}/{u:.0f}_{v:.0f}', split=SPLIT_R[pl], place='rg_' + pl, src='rg', tag='beside', frame=f['stem'] + '.jpg')
        print(stem, n, 'beside')
    host = []
    for seq in sorted(os.listdir(a.osdar)):
        if not os.path.exists(os.path.join(a.osdar, seq, 'truth.json')):
            continue
        t = json.load(open(os.path.join(a.osdar, seq, 'truth.json'), encoding='utf-8')); F = t['frames']; sid = seq.split('_')[0]; last = len(F) - 1; ci = next((i for i in range(last, -1, -1) if F[i]['ego_centre'] and F[i]['boxes2d'] + [0] * (sid == '19')), None)
        if ci is None or sid == '3':
            continue
        B = [b['box'] for b in F[ci]['boxes2d']] + [full(r, L.OSDAR_TOP) for r in L.OSDAR.get(seq, [])]; ec = np.array(F[ci]['ego_centre']); k = np.polyfit(ec[-8:, 0], ec[-8:, 1], 1); Xm = min(168.0, max(60.0, 1.5 * ec[-1, 0])); img = cv2.imread(os.path.join(a.osdar, seq, 'frames', F[ci]['frame']))
        for X in np.exp(np.linspace(math.log(45), math.log(Xm), 4)):
            Y = float(np.interp(X, ec[:, 0], ec[:, 1])) if X <= ec[-1, 0] else float(np.polyval(k, X)); hp = HK / X; v = 355.3 + 4655 * t['cam_h_m'] / X; key = dict(split=SPLIT_O[sid], place='osdar' + sid, src='osdar', frame=seq + '/' + F[ci]['frame'])
            if v < 700 and 60 < 670.3 - 4655 * Y / X < 1220 and not hit(B, 670.3 - 4655 * Y / X, v, hp):
                host.append((img, (670.3 - 4655 * Y / X, v), hp, key))
            for sd in (-1, 1):
                u = 670.3 - 4655 * (Y - sd * rng.uniform(2.2, 3.6)) / X
                if 40 < u < 1240 and v < 700 and not hit(B, u, v, hp):
                    add(img, (u, v), hp, cls='nothing', obj=f'x{seq}/{u:.0f}_{v:.0f}', tag='beside', **key)
    # ---------- cut-outs on the track ----------
    C = collections.defaultdict(list)
    for src, stem, name in CUTS:
        if src == 'rg':
            r = next(r for r in L.RG[stem] if r[1] == name); box = full(r, L.RG_TOP); img = cv2.imread(rk(stem)); hpf = rg_hp(box[3]); sp = SPLIT_R[RGP[int(stem[:2])]]
        else:
            r = next(r for r in L.OSDAR[stem] if r[1] == name); box = full(r, L.OSDAR_TOP); t = json.load(open(os.path.join(a.osdar, stem, 'truth.json'), encoding='utf-8')); img = cv2.imread(os.path.join(a.osdar, stem, 'frames', t['frames'][-1]['frame'])); hpf = r[6]; sp = SPLIT_O[stem.split('_')[0]]
        c = grabcut(img, box)
        if c is None:
            print('no cut-out', stem, name); continue
        C[sp].append((r[0], f'{stem[:2]}_{name}', c[:2], c[2] / hpf * 1.7)); t = np.full((110, 110, 3), (200, 80, 200), np.uint8); z = 100 / max(c[1].shape); q = cv2.resize(c[0], None, fx=z, fy=z); w = cv2.resize(c[1], (q.shape[1], q.shape[0]), interpolation=cv2.INTER_NEAREST)[..., None]; y, x = q.shape[:2]; t[10:10 + y, :x] = np.where(w > 0, q, t[10:10 + y, :x]); cv2.putText(t, f'{sp[:2]} {name[:11]} {c[2] / hpf * 1.7:.1f}m', (0, 8), 0, .3, (255, 255, 255), 1); tiles.append(t)
    P = []
    for f in T:                                                               # persons for TRAIN, cut by the segmenter's own label
        if RGP[int(f['stem'][:2])] == 'yard' and not any(x in f['tags'] for x in ('lying', 'crouching', 'costume')) and int(f['stem'][-4:]) % 7 == 0:
            P += [(f['stem'], b['box']) for b in f['boxes'] if b['cls'] == 'person' and not b['truncated'] and 70 < b['box'][3] - b['box'][1] < 200 and 2 < (b['box'][3] - b['box'][1]) / (b['box'][2] - b['box'][0]) < 4]
    sys.path.insert(0, os.environ.get('V25_EVAL', os.path.join(HERE, '..'))); import paste_real as PR; n = 0
    for i in rng.permutation(len(P)):
        stem, box = P[i]; lab = cv2.imread(os.path.join(a.rg, 'seg', 'labels', stem + '.png'), cv2.IMREAD_UNCHANGED); c = PR.make_cut(cv2.imread(rk(stem)), lab, box) if lab is not None else None
        if c is not None and c[1].shape[0] > .85 * (box[3] - box[1]) and c[1].mean() > .35:
            C['pers'].append(('person', f'{stem}_{box[0]:.0f}', (c[0], (c[1] > 0).astype(np.uint8)), 1.7)); n += 1
        if n >= NPERS:
            break
    for sp, n in list(NPASTE.items()) + [('pers', NPERS)]:
        s0 = 'train' if sp == 'pers' else sp; hosts = [h for h in host if h[3]['split'] == s0]; pls = [p for p, s in SPLIT_R.items() if s == s0 and p in CENTRE]; done = t = 0
        use_o = [bool(hosts) and rng.uniform() < .25 for _ in range(n)]
        while done < n and t < 4000:
            t += 1; cls, name, cut, hm = C[sp][done % len(C[sp])]
            if use_o[done]:
                img, (u, v), hp, key = hosts[rng.integers(len(hosts))]; img = img.copy()
            else:
                pl = str(rng.choice(pls)); rid = int(rng.choice([r for r, p in RGP.items() if p == pl and r in by and r not in (11, 12, 13, 14, 42, 55, 59)])); f = by[rid][rng.integers(len(by[rid]))]; v = rng.uniform(262, 400); hp = rg_hp(v); u = CENTRE[pl]; img = None
                if hit([b['box'] for b in f['boxes']], u, v, hp):
                    continue
                img = cv2.imread(rk(f['stem'])); key = dict(split=s0, place='rg_' + pl, src='rg', frame=f['stem'] + '.jpg')
            u = u + rng.uniform(-.6, .6) * hp / 1.7
            if not paste(img, cut, (u, v), hm * hp / 1.7, rng):
                continue
            done += 1; add(img, (u, v), hp, cls=cls, obj=f'paste/{name}', tag='on_track_pasted', **key)
            if done <= 34:
                p = S[-1]['patches'][0]; q = next((x for x in reversed(S) if x['obj'] == S[-1]['obj'] and x['size'] in (30, 20)), S[-1]); z = q['size']; b = cv2.resize(q['patches'][0][110 - 2 * z:110 + z, 80 - int(1.5 * z):80 + int(1.5 * z)], (110, 110), interpolation=cv2.INTER_CUBIC); cv2.putText(b, f'{sp[:2]} {name[:14]}', (0, 8), 0, .3, (0, 255, 255), 1); tiles.append(b)
        print(sp, done, 'pasted', len(C[sp]), 'cut-outs')
    for s in S:
        if s['tag'] == 'beside' and s['size'] == 20 and rng.uniform() < .35:
            z = 20; b = cv2.resize(s['patches'][0][110 - 2 * z:110 + z, 80 - 30:80 + 30], (110, 110), interpolation=cv2.INTER_CUBIC); cv2.putText(b, f'{s["split"][:2]} {s["place"][-7:]}', (0, 8), 0, .3, (255, 255, 0), 1); tiles.append(b)
    while len(tiles) % 17:
        tiles.append(tiles[0] * 0)
    cv2.imwrite(a.sheet, np.vstack([np.hstack(tiles[i:i + 17]) for i in range(0, len(tiles), 17)]), [1, 90]); pickle.dump(S, open(a.out, 'wb')); print(len(S), collections.Counter((s['split'], s['cls'], s['tag']) for s in S if s['size'] == 20))


if __name__ == '__main__':
    main()
