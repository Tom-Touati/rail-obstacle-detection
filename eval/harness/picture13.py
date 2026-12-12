"""Step 13 pictures from the kept records of cls13.py (B13_KEEP) and external13.py.
    python picture13.py contrast RIDE_DIR LABELS.json OUT.jpg [EXT_DIR]     rows = cases; columns = raw crop | expected background | contrast of this picture |
                                                                           accumulated contrast | registered mean with the masks (green = threshold piece,
                                                                           blue = GrabCut, red = SAM, yellow box = by-eye label)
    python picture13.py alpha RIDE_DIR LABELS.json OUT.jpg                 rows = worker cases; columns = the crops the classifiers get, alpha shown as a
                                                                           brightened region, with p(person) written on each"""
import json, os, pickle, sys

import cv2
import numpy as np

import contrast13 as C
import ride13 as R13

X0, X1, Y0, Y1, UP = C.col(-4.0), C.col(4.0), C.row(3.4), C.row(-1.2), 2
cut = lambda im: cv2.resize(im[Y0:Y1, X0:X1], None, fx=UP, fy=UP, interpolation=cv2.INTER_CUBIC)
txt = lambda im, s, y=14, c=(0, 255, 255): cv2.putText(im, s, (4, y), cv2.FONT_HERSHEY_SIMPLEX, 0.42, c, 1, cv2.LINE_AA)


def outline(im, mask, colour):
    m = cv2.resize(mask[Y0:Y1, X0:X1].astype(np.uint8), None, fx=UP, fy=UP, interpolation=cv2.INTER_NEAREST); cs, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE); cv2.drawContours(im, cs, -1, colour, 1)


def row_of(k, title, boxes=(), pieces=None, masks=None, gc=None, sam=None):
    t = [cut(k['crop']), cut(k['exp']), cut(C.heat(k['z1'])), cut(C.heat(k['za'])), cut(k['mean'])]
    zx0, zx1, zy0, zy1 = [(C.col(-C.HX) - X0) * UP, (C.col(C.HX) - X0) * UP, (C.row(C.ZONE_Y[1]) - Y0) * UP, (C.row(C.ZONE_Y[0]) - Y0) * UP]
    for im in (t[0], t[3]): cv2.rectangle(im, (zx0, max(0, zy0)), (zx1, min(im.shape[0] - 1, zy1)), (160, 160, 160), 1)
    if masks: outline(t[4], masks[0], (0, 255, 0))
    if gc is not None: outline(t[4], gc, (255, 128, 0))
    if sam is not None: outline(t[4], sam, (0, 0, 255))
    for b in boxes:
        for im in (t[0], t[4]): cv2.rectangle(im, (int((b[0] - X0) * UP), int((b[1] - Y0) * UP)), (int((b[2] - X0) * UP), int((b[3] - Y0) * UP)), (0, 255, 255), 1)
    txt(t[0], title)
    if pieces: txt(t[4], f"piece {pieces[0]['h']:.1f} m high, {pieces[0]['w']:.1f} m wide; {len(pieces)} standing pieces in the zone", t[4].shape[0] - 6, (0, 255, 0))
    else: txt(t[4], 'no standing piece', t[4].shape[0] - 6, (0, 255, 0))
    return np.concatenate(t, 1)


def contrast(rd, labf, path, ext=None):
    D = pickle.load(open(os.path.join(rd, 'ride13.pkl'), 'rb'))['rec']; LAB = json.load(open(labf, encoding='utf-8'))['boxes']; rows = []
    head = np.zeros((22, 5 * (X1 - X0) * UP, 3), np.uint8)
    for j, s in enumerate(('raw crop at the radar echo (grey box = search zone)', 'expected background (sideways continuation)', 'contrast z, this picture', 'contrast z, accumulated over 15 pictures', 'registered mean + masks: green piece, blue GrabCut, red SAM')): cv2.putText(head, s, (j * (X1 - X0) * UP + 4, 15), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (255, 255, 255), 1, cv2.LINE_AA)
    rows.append(head); names = {'r3': 'near worker echo', 'r1': 'far worker echo', 'r0': 'tripod echo', 'r2': 'switch-2 echo (nothing stands there)', 'v850': 'clear track, virtual place', 'v700': 'clear track, virtual place', 'v500': 'clear track, virtual place'}
    for i in sorted(D):
        for eid, r in D[i].items():
            if 'keep' not in r: continue
            L = LAB.get(str(i), {}); B = [R13.to_metric(b, r['place']) for b in L.values()]
            rows.append(row_of(r['keep'], f"{names.get(eid, eid)}, {r['z']:.0f} m, picture {i}", B, r['pieces'], [R13.unpack(m) for m in r['masks']], R13.unpack(r['gc']) if 'gc' in r else None, R13.unpack(r['sam']) if 'sam' in r else None))
    if ext:
        E = pickle.load(open(os.path.join(ext, 'external13_keep.pkl'), 'rb'))
        for r in E['rec']:
            if 'keep' not in r: continue
            x = E['meta'][r['j']]; k = r['keep']; B = [R13.to_metric(x['box'], k['place'])] if 'box' in x else []; P = k['pieces']
            rows.append(row_of(dict(k, za=k['z1']), f"external {x['src']} {x['rec']}: {x.get('cls', x['cat'])}, {x['s']:.0f} px per m (single picture)", B, P, [p['mask'] for p in P[:1]], C.grabcut(k['crop'], P[0]['mask']) if P else None))
    cv2.imwrite(path, np.concatenate(rows, 0), [cv2.IMWRITE_JPEG_QUALITY, 88])


def alpha(rd, labf, path):
    D = pickle.load(open(os.path.join(rd, 'ride13.pkl'), 'rb'))['rec']; K = pickle.load(open(os.path.join(rd, 'ride13_cls.pkl'), 'rb')); ip = K['names'].index('person'); rows = []
    cols = [('sys', 'plain CLIP, system place'), ('lab_pc', 'plain, on the label'), ('lab_ring', 'ring on the label'), ('lab_a', 'Alpha-CLIP, label box'), ('lab_a_2', 'Alpha-CLIP, label, 2 x'), ('fc_ring', 'ring, far-crop piece'), ('fc_a', 'Alpha-CLIP, far-crop piece'), ('fc_a_2', 'Alpha-CLIP, far-crop, 2 x'), ('a_thr', 'Alpha-CLIP, contrast piece'), ('a_sam', 'Alpha-CLIP, SAM mask')]
    for i in sorted(D):
        for eid, r in D[i].items():
            if 'keep' not in r or eid not in ('r3', 'r1') or (i, eid) not in K['P']: continue
            k = r['keep']; P = K['P'][(i, eid)]; t = []
            for v, lab in cols:
                c = k['views'].get(v)
                if c is None: c = np.zeros((224, 224, 3), np.uint8); txt(c, lab); txt(c, 'no region', 120); t.append(c); continue
                c = c.copy(); a = k['alphas'].get(v)
                if a is not None: c = (c * (0.45 + 0.55 * np.clip(a, 0, 1))[..., None]).astype(np.uint8)
                p = P.get(v + '|b16', P.get(v)); txt(c, lab); txt(c, f'p(person) {float(p[ip]):.2f}; best: {K["names"][int(p.argmax())]}', 216, (255, 255, 255)); t.append(c)
            txt(t[0], f"{'near' if eid == 'r3' else 'far'} worker, {r['z']:.0f} m", 30, (0, 255, 0)); rows.append(np.concatenate(t, 1))
    cv2.imwrite(path, np.concatenate(rows, 0), [cv2.IMWRITE_JPEG_QUALITY, 88])


if __name__ == '__main__':
    (contrast if sys.argv[1] == 'contrast' else alpha)(*sys.argv[2:])
