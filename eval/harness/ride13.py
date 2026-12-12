"""Step 13: the contrast / segmentation / classification study on the ride, causal, picture by picture.
    python ride13.py run   FRAMES_DIR ECHO.json OUT_DIR [first last]     contrast13 on every radar echo farther than Z_MIN -> OUT_DIR/ride13.pkl
                                                                         (per picture and echo: place, peaks, pieces with masks, GrabCut mask)
    python ride13.py sheet FRAMES_DIR ECHO.json OUT.jpg ID f1,f2,...      registered crops of one echo with a 0.5 m grid (for the by-eye labels)
    python ride13.py table OUT_DIR LABELS.json                           tables per range bin (z before / after accumulation, pieces, IoU, false pieces)
ECHO.json = the dump of variants/bg13.py (v29_s13d). LABELS.json = eval/harness/labels13.json: by-eye places of the two workers in the registered
crop of echo r3 at key pictures (lateral place of each worker, foot height), interpolated between; used ONLY to score, never by the method.
Never reads evaluate.py."""
import glob, json, os, pickle, sys, time

import cv2
import numpy as np

import contrast13 as C

Z_MIN = 150.0


def frames(d):
    return sorted(glob.glob(os.path.join(d, '*.jpg')))


VIRTUAL = (500.0, 700.0, 850.0); TRIPOD_S = 1221.92      # line places (m) with plain track and nothing on them, seen through the tripod echo's range (scoring only)
q8 = lambda z: np.clip(cv2.resize(z, (C.W // 2, C.H // 2), interpolation=cv2.INTER_AREA) * 20, 0, 255).astype(np.uint8)


def echoes(E, i):
    out = [e for e in E[i]['echoes'] if e['z'] >= Z_MIN]; r0 = next((e for e in E[i]['echoes'] if e['id'] == 'r0'), None)
    if r0 is not None:
        for P in VIRTUAL:
            z = r0['z'] - (TRIPOD_S - P)
            if z >= Z_MIN: out.append(dict(id=f'v{P:.0f}', z=z, s=r0['s'] * r0['z'] / z, u=r0['u'], v=r0['vh'] + (r0['v'] - r0['vh']) * r0['z'] / z, vh=r0['vh'], cls='virtual', conf=0.0))
    return out


def run(fd, ef, od, a=0, b=10 ** 9, hook=None):
    """hook(i, e, o, r, P): called per picture and echo with the contrast output o, the record r and the centre zone's pieces P (classifier, SAM, pictures)"""
    FR = frames(fd); E = json.load(open(ef, encoding='utf-8')); SB = C.Stabiliser(); st = {}; out = {}; t0 = time.time(); n = 0; tt = dict(step=0.0, seg=0.0, gc=0.0)
    for i in range(a, min(b + 1, len(FR))):
        img = cv2.imread(FR[i]); t = time.perf_counter(); sb = SB.step(img); tt['stab'] = tt.get('stab', 0.0) + time.perf_counter() - t; rec = {}
        for e in echoes(E, i):
            t = time.perf_counter(); o = st.setdefault(e['id'], C.Echo()).step(img, e['u'], e['v'], e['s'], sb); tt['step'] += time.perf_counter() - t; n += 1
            t = time.perf_counter(); P = {k: C.pieces(o['za'], k) for k in 'clr'}; P1 = C.pieces(o['z1'], 'c'); tt['seg'] += time.perf_counter() - t; nm = lambda p: {k: v for k, v in p.items() if k != 'mask'}
            r = dict(z=e['z'], s=e['s'], cls=e['cls'], conf=e['conf'], place=o['place'], n=o['n'], q=o['shift'][2], pk1={k: C.peak(o['z1'], k) for k in 'clr'}, pka={k: C.peak(o['za'], k) for k in 'clr'}, z1q=q8(o['z1']), zaq=q8(o['za']),
                     pieces=[nm(p) for p in P['c']], masks=[np.packbits(p['mask']) for p in P['c'][:3]], pieces1=[nm(p) for p in P1], masks1=[np.packbits(p['mask']) for p in P1[:1]], ctl=[nm(p) for p in P['l'] + P['r']])
            if P['c']:
                t = time.perf_counter(); g = C.grabcut(o['mean'], P['c'][0]['mask']); tt['gc'] += time.perf_counter() - t; r['gc'] = np.packbits(g); r['gc_shape'] = C.shape(g)
            if hook is not None: hook(i, e, o, r, P['c'])
            rec[e['id']] = r
        out[i] = rec
        if i % 100 == 0: print(i, round(time.time() - t0), flush=True)
    ms = {k: round(1000 * v / max(n if k != 'stab' else len(out), 1), 1) for k, v in tt.items()}; print('ms per echo and picture (stab: per picture; one core, unoptimised):', ms)
    os.makedirs(od, exist_ok=True); pickle.dump(dict(rec=out, ms=ms, n=n), open(os.path.join(od, os.environ.get('B13_OUT', 'ride13') + '.pkl'), 'wb')); return out


def unpack(b):
    return np.unpackbits(b)[:C.H * C.W].reshape(C.H, C.W).astype(bool)


def sheet(fd, ef, path, eid, ks):
    FR = frames(fd); E = json.load(open(ef, encoding='utf-8')); SB = C.Stabiliser(); ec = C.Echo(); rows = []; first = next(i for i in range(len(E)) if any(e['id'] == eid for e in E[i]['echoes']))
    for i in range(first, max(ks) + 1):
        img = cv2.imread(FR[i]); sb = SB.step(img); e = next((e for e in E[i]['echoes'] if e['id'] == eid), None)
        if e is None: continue
        o = ec.step(img, e['u'], e['v'], e['s'], sb)
        if i in ks:
            x0, x1, y0, y1 = C.col(-3.0), C.col(4.5), C.row(3.5), C.row(-1.0); t = []
            for im in (o['crop'], o['mean']):
                c = cv2.resize(im[y0:y1, x0:x1], None, fx=4, fy=4, interpolation=cv2.INTER_CUBIC)
                for xm in np.arange(-3.0, 4.51, 0.5):
                    X = int((C.col(xm) - x0) * 4); cv2.line(c, (X, 0), (X, 6 if xm % 1 else 12), (0, 255, 255), 1); cv2.line(c, (X, c.shape[0] - 12), (X, c.shape[0]), (0, 255, 255), 1)
                    if xm % 1 == 0: cv2.putText(c, f'{xm:.0f}', (X + 2, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 255, 255), 1)
                for ym in np.arange(-1.0, 3.51, 0.5):
                    Y = int((C.row(ym) - y0) * 4); cv2.line(c, (0, Y), (8 if ym % 1 else 16, Y), (0, 255, 255), 1); cv2.line(c, (c.shape[1] - 12, Y), (c.shape[1], Y), (0, 255, 255), 1)
                    if ym % 1 == 0: cv2.putText(c, f'{ym:.0f}', (18, Y + 4), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 255, 255), 1)
                t.append(c)
            cv2.putText(t[0], f'{i} {eid} {e["z"]:.0f} m', (60, 40), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 1); rows.append(np.concatenate(t, 1))
    cv2.imwrite(path, np.concatenate(rows, 0), [cv2.IMWRITE_JPEG_QUALITY, 90])


ROLE = {'r3': 'person_near', 'r1': 'person_far', 'r0': 'tripod (hidden behind the workers)', 'r2': 'switch-2 echo', 'v500': 'clear track', 'v700': 'clear track', 'v850': 'clear track'}
BINS = [(900, 1200), (800, 900), (700, 800), (600, 700), (500, 600), (450, 500), (400, 450), (300, 400), (150, 300)]


def to_metric(box, place):
    px, py, k = place; return [(box[0] - px) / k, (box[1] - py) / k, (box[2] - px) / k, (box[3] - py) / k]


def box_mask(b, grow=0.0):
    m = np.zeros((C.H, C.W), bool); g = grow * C.G; m[max(0, int(round(b[1] - g))):max(0, int(round(b[3] + g))), max(0, int(round(b[0] - g))):max(0, int(round(b[2] + g)))] = True; return m


def iou_box(mask, b):
    yy, xx = np.nonzero(mask); a = [xx.min(), yy.min(), xx.max() + 1, yy.max() + 1]; iw = min(a[2], b[2]) - max(a[0], b[0]); ih = min(a[3], b[3]) - max(a[1], b[1])
    return max(0.0, iw) * max(0.0, ih) / ((a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - max(0.0, iw) * max(0.0, ih))


def on_box(p, b, grow=0.2):
    cx, cy = 0.5 * (p['box'][0] + p['box'][2]), 0.5 * (p['box'][1] + p['box'][3]); g = grow * C.G; return b[0] - g <= cx <= b[2] + g and b[1] - g <= cy <= b[3] + g


def score(D, LAB):
    """per picture and echo: the z at the labelled workers, the clutter z, whether a standing piece sits on a worker, IoU -> list of dicts"""
    out = []; sm = lambda q: cv2.blur(q.astype(np.float32) / 20, (max(1, int(C.BOX_W * C.G / 2)), max(1, int(C.BOX_H * C.G / 2)))); up = lambda a: cv2.resize(a, (C.W, C.H), interpolation=cv2.INTER_LINEAR)
    for i, rec in sorted(D.items()):
        L = LAB.get(str(i))
        for eid, r in rec.items():
            x = dict(i=i, id=eid, z=r['z'], zc1=r['pk1']['c'][0], zca=r['pka']['c'][0], zk1=max(r['pk1']['l'][0], r['pk1']['r'][0]), zka=max(r['pka']['l'][0], r['pka']['r'][0]), np=len(r['pieces']), np1=len(r['pieces1']), nctl=len(r['ctl']), lab=L is not None)
            if L is not None:
                B = {k: to_metric(b, r['place']) for k, b in L.items()}; own = B.get(ROLE.get(eid)); allm = np.zeros((C.H, C.W), bool)
                for b in B.values(): allm |= box_mask(b, 0.4)
                z1, za = up(sm(r['z1q'])), up(sm(r['zaq'])); zone = C.HM['c']; inb = [b for b in B.values() if b[2] > C.col(-C.HX) and b[0] < C.col(C.HX)]
                x['in_zone'] = len(inb); x['zbg1'] = float(z1[zone & ~allm].max()); x['zbga'] = float(za[zone & ~allm].max())
                wm = np.zeros((C.H, C.W), bool)
                for b in ([own] if own else B.values()): wm |= box_mask(b, 0.1)
                wm &= zone
                if wm.any(): x['zo1'] = float(z1[wm].max()); x['zoa'] = float(za[wm].max())
                onw = [any(on_box(p, b) for b in B.values()) for p in r['pieces']]; x['false'] = sum(not o for o in onw); x['false1'] = sum(not any(on_box(p, b) for b in B.values()) for p in r['pieces1'])
                x['best_on'] = bool(onw and onw[0]); x['any_on'] = any(onw)
                if own:
                    k = next((j for j, p in enumerate(r['pieces']) if on_box(p, own)), None); x['own_any'] = k is not None; x['own_best'] = k == 0
                    k1 = next((j for j, p in enumerate(r['pieces1']) if on_box(p, own)), None); x['own_any1'] = k1 is not None
                    if k is not None:
                        p = r['pieces'][k]; x['h'] = p['h']; x['w'] = p['w']
                        if k < len(r['masks']): x['iou'] = iou_box(unpack(r['masks'][k]), own)
                        if k == 0 and 'gc' in r: x['iou_gc'] = iou_box(unpack(r['gc']), own); x['h_gc'] = r['gc_shape']['h']
                        if k == 0 and 'sam' in r and unpack(r['sam']).any(): x['iou_sam'] = iou_box(unpack(r['sam']), own); x['h_sam'] = r['sam_h']
            else: x['false'] = len(r['pieces']); x['false1'] = len(r['pieces1'])
            out.append(x)
    return out


def lasting(flags, zs, gap=5, share=0.9):
    """the step-9 rule on a per-picture flag: first picture from which >= 90 % of the later ones are true and no miss run is longer than `gap` -> its range"""
    n = len(flags)
    for a in range(n):
        if not flags[a]: continue
        f = flags[a:]; run = mx = 0
        for v in f:
            run = 0 if v else run + 1; mx = max(mx, run)
        if np.mean(f) >= share and mx <= gap: return zs[a]
    return None


def table(od, labf, name='ride13'):
    D = pickle.load(open(os.path.join(od, name + '.pkl'), 'rb')); LAB = json.load(open(labf, encoding='utf-8'))['boxes']; S = score(D['rec'], LAB); md = lambda v: f'{np.median(v):.1f}' if len(v) else '-'; out = [f"time per echo and picture, one core: {D['ms']}"]
    out.append('\nObject z (largest box-smoothed z inside the worker\'s label box) single picture -> accumulated; clutter = largest z in the search zone outside the labelled workers; control = beside the zone. Medians per range bin of the echo.\n')
    out.append('| echo | range m | pictures | z at the worker, 1 -> acc | clutter z in the zone, 1 -> acc | control zones z, 1 -> acc | worker z above the zone\'s clutter (share of pictures), 1 -> acc | standing piece on the worker: any, 1 -> acc; best piece | IoU with the label box: threshold piece / GrabCut' + (' / SAM' if any('iou_sam' in x for x in S) else '') + ' | piece height m (label 1.6-1.8) |'); out.append('|---|---|---|---|---|---|---|---|---|---|')
    for eid in ('r3', 'r1'):
        for a, b in BINS:
            X = [x for x in S if x['id'] == eid and a <= x['z'] < b and x['lab'] and 'zo1' in x]
            if not X: continue
            g = lambda k: [x[k] for x in X if k in x]; sh = lambda k: f"{100 * np.mean([x.get(k, False) for x in X]):.0f}"
            out.append(f"| {ROLE[eid]} | {a}-{b} | {len(X)} | {md(g('zo1'))} -> {md(g('zoa'))} | {md(g('zbg1'))} -> {md(g('zbga'))} | {md(g('zk1'))} -> {md(g('zka'))} | {100 * np.mean([x['zo1'] > x['zbg1'] for x in X]):.0f} -> {100 * np.mean([x['zoa'] > x['zbga'] for x in X]):.0f} % | {sh('own_any1')} -> {sh('own_any')} %; {sh('own_best')} % | {md(g('iou'))} / {md(g('iou_gc'))}" + (f" / {md(g('iou_sam'))}" if any('iou_sam' in x for x in S) else '') + f" | {md(g('h'))} (GrabCut {md(g('h_gc'))}" + (f", SAM {md(g('h_sam'))}" if any('h_sam' in x for x in S) else '') + ") |")
    out.append('\nWhere nothing stands at the echo (the switch-2 echo; three virtual places on plain track) and the control zones beside the track: standing pieces per picture that are on no labelled worker (pictures 215-453: the workers beyond are told apart by their labels; other pictures: every piece).\n')
    out.append('| place | range m | pictures | with >= 1 false standing piece, accumulated (single picture) | false pieces per picture | pieces per picture in the two control zones | zone peak z, 1 -> acc |'); out.append('|---|---|---|---|---|---|---|')
    for name_, ids in (('switch-2 echo', ('r2',)), ('tripod echo (tripod hidden)', ('r0',)), ('clear track (virtual)', ('v500', 'v700', 'v850'))):
        for a, b in BINS:
            X = [x for x in S if x['id'] in ids and a <= x['z'] < b]
            if not X: continue
            out.append(f"| {name_} | {a}-{b} | {len(X)} ({sum(x['lab'] for x in X)} labelled) | {100 * np.mean([x['false'] > 0 for x in X]):.0f} % ({100 * np.mean([x['false1'] > 0 for x in X]):.0f} %) | {np.mean([x['false'] for x in X]):.2f} | {np.mean([x['nctl'] for x in X]):.2f} | {md([x['zc1'] for x in X])} -> {md([x['zca'] for x in X])} |")
    out.append('\nLasting (step-9 rule: 90 % of the later labelled pictures, no miss run over 1 s), range of the echo from which a standing piece sits on its worker:')
    for eid in ('r3', 'r1'):
        X = [x for x in S if x['id'] == eid and x['lab'] and 'zo1' in x]
        for k, lab in (('own_any', 'any piece, accumulated'), ('own_best', 'the best piece, accumulated'), ('own_any1', 'any piece, single picture')):
            z = lasting([x.get(k, False) for x in X], [x['z'] for x in X]); out.append(f"  {ROLE[eid]}: {lab}: {'never' if z is None else f'{z:.0f} m'} (labels cover {X[0]['z']:.0f}-{X[-1]['z']:.0f} m)")
    s = '\n'.join(out); print(s); open(os.path.join(od, name + '_table.md'), 'w', encoding='utf-8').write(s + '\n'); return S


if __name__ == '__main__':
    if sys.argv[1] == 'run': run(sys.argv[2], sys.argv[3], sys.argv[4], *[int(x) for x in sys.argv[5:7]])
    elif sys.argv[1] == 'table': table(sys.argv[2], sys.argv[3], *sys.argv[4:5])
    elif sys.argv[1] == 'sheet': sheet(sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5], [int(x) for x in sys.argv[6].split(',')])
