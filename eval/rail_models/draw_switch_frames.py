"""Grid picture: each labelled switch, one frame where its blade-tip end is about AHEAD m ahead; columns = picture, Mask2Former-RailSem19 rail,
BiSeNetV2 rail-raised, Rail-Net (cyan) + TEP-Net (yellow) rail lines. Cyan / magenta ticks at the left = label's blade-tip / clear end rows.
python draw_switch_frames.py OUT_DIR LABELS DATA_DIR out.jpg [AHEAD=60]"""
import json, os, sys
import cv2
import numpy as np

od, labp, dd, outp = sys.argv[1:5]; AHEAD = float(sys.argv[5]) if len(sys.argv) > 5 else 60.0
LAB = json.load(open(labp, encoding='utf-8')); SIMX = os.path.expanduser('~/harness_dino/data/simx'); RF = os.path.expanduser('~/night_p2/frames')
ANCH = np.arange(200, 711, 10); CW, CH = 560, 300
tiles = []
for pkn in ('ride', 'x_rg13_A', 'x_rg54_A', 'x_rg48_A'):
    pk = json.load(open(os.path.join(dd, pkn + '.json'), encoding='utf-8')); g = pk.get('geometry') or {}
    FTH = g.get('F_TIMES_H', 10572.0)
    L = [json.loads(l) for l in open(os.path.join(dd, 'span_d0_%s.jsonl' % pkn), encoding='utf-8')]
    lines = {json.loads(l)['k']: json.loads(l) for l in open(os.path.join(od, 'lines_%s.jsonl' % pkn), encoding='utf-8')}
    for sw in LAB[pkn]['switches']:
        pa = sw['points_at']; ce = 's1' if pa == 's0' else 's0'; tgt = sw[pa] - AHEAD
        e = min(L, key=lambda e: abs(e['odo'] - tgt)); k = e['k']; f = pk['frames'][k]
        img = f['img']; stem = f.get('stem') or os.path.splitext(os.path.basename(img))[0]
        for alt in (os.path.join(SIMX, pkn, os.path.basename(img)), os.path.join(RF, os.path.basename(img))):
            if not os.path.exists(img): img = alt
        im = cv2.imread(img); vh = e['vh']; H, W = im.shape[:2]
        cen = [r[-1] for r in e['prof'] if len(r) >= 7]; uc = int(np.median(cen[-5:])) if cen else W // 2
        x0 = int(np.clip(uc - CW // 2, 0, W - CW)); y0 = int(np.clip(vh - 10, 0, H - CH)); y1 = H
        def crop(a): return cv2.resize(a[y0:y1, x0:x0 + CW], (CW, CH))
        m2 = cv2.imread(os.path.join(od, 'm2f', pkn, stem + '.png'), 0); bs = cv2.imread(os.path.join(od, 'bise', pkn, stem + '.png'), 0)
        A = im.copy(); B = im.copy(); B[m2 > 127] = (0, 0, 255); C = im.copy(); C[bs > 127] = (0, 255, 0); D = im.copy()
        rec = lines.get(k, {})
        for xs in rec.get('railnet', []):
            for x, v in zip(xs, ANCH):
                if x >= 0: cv2.circle(D, (int(x), int(v)), 3, (255, 255, 0), -1)
        for rail in rec.get('tep', []) or []:
            if len(rail) > 1: cv2.polylines(D, [np.array(rail, np.int32)], False, (0, 255, 255), 2)
        for P in (A, B, C, D):
            for key, col in ((pa, (255, 255, 0)), (ce, (255, 0, 255))):
                z = sw[key] - e['odo']
                if z > 5:
                    v = int(vh + FTH / z)
                    if v < H: cv2.line(P, (x0, v), (x0 + 40, v), col, 3)
        row = [crop(P) for P in (A, B, C, D)]
        cv2.putText(row[0], '%s k%d: tips %.0f m, clear %.0f m ahead' % (sw['name'][:28], k, sw[pa] - e['odo'], sw[ce] - e['odo']), (6, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 2)
        for t, s in zip(row[1:], ('Mask2Former RailSem19: rail', 'BiSeNetV2: rail-raised', 'Rail-Net (cyan) + TEP-Net (yellow)')):
            cv2.putText(t, s, (6, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
        tiles.append(np.hstack(row))
cv2.imwrite(outp, np.vstack(tiles), [cv2.IMWRITE_JPEG_QUALITY, 85]); print(outp, len(tiles))
