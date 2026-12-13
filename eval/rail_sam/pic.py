"""python pic.py OUT.jpg LABELS PK:IDX ... : one panel per labelled switch (IDX = its index in LABELS[PK]['switches']): the video-mode pass (run_video.Video)
runs causally over the WARM pictures before the panel's picture, where the switch's nearer end is AHEAD m ahead; drawn on that picture: our rails' SAM
masks (red / green) and traced centre lines, the branch lines (blue = SAM on ridge seeds, orange = our masks off our rails) mapped back from track
coordinates, the accumulated spans of the pass so far (yellow row = START / tips, magenta row = END / clear), and the labels (white rows, dashed).
Never reads evaluate.py."""
import json, os, sys
import cv2, numpy as np, torch
import common as C, chain as CH, run_sam as RS, run_video as RV, spans_sam as SS

AHEAD = float(os.environ.get('AHEAD', '45')); WARM = int(os.environ.get('WARM', '30'))


def hrow(im, geo, z, col, dashed=False, txt=''):
    if not (geo.z(geo.H - 1) <= z <= 400): return
    y = int(geo.y(z))
    for x in range(0, geo.W, 24 if dashed else 1):
        cv2.line(im, (x, y), (min(geo.W - 1, x + (12 if dashed else 1)), y), col, 2)
    if txt: cv2.putText(im, txt, (geo.W - 300, y - 4), 0, 0.55, col, 2)


if __name__ == '__main__':
    outp, labp = sys.argv[1:3]; LAB = json.load(open(labp, encoding='utf-8')); V = RV.Video(os.environ.get('SIZE', 'small')); panels = []
    for a in sys.argv[3:]:
        pkn, idx = a.split(':'); sw = LAB[pkn]['switches'][int(idx)]; pk, g, L = C.load(pkn)
        j = min(range(len(L)), key=lambda j: abs(L[j]['odo'] + AHEAD - sw['s0'])); sel = L[max(0, j - 2 * WARM):j + 1:2]
        V.sess = None; V.prev_x = None; V.prev_c = None; V.hist = [[], []]; A = SS.Acc()
        for e in sel:
            bgr = cv2.imread(C.img_path(pk, e['k'])); st, geo, T, z_near = V.step(bgr, e, g)
            if st is None: continue
            if not V.img_fresh: V.img.set_image(bgr[:, :, ::-1].copy())
            fr = RS.branches(V.img, T, geo, st['R'], z_near, (st['R'][0]['xs'][0], st['R'][1]['xs'][0])); fr.update(k=e['k'], odo=e['odo']); A.add(fr)
        R, seeds, (yl, xl_, yr, xr_) = RS.frame.last; o = bgr.copy()
        for r, col in zip(R, ((0, 0, 255), (0, 255, 0))):
            if r.get('mask') is not None: o[r['mask']] = (0.4 * np.array(col) + 0.6 * o[r['mask']]).astype(np.uint8)
            for y, x in zip(r['ys'], r['xs']): cv2.circle(o, (int(x), int(y)), 0, col, -1)
        for l in fr['lines']:
            z = fr['z_near'] + np.array(l['ii']) * 0.25; y = geo.y(z); a0 = np.interp(y, yl, xl_); b0 = np.interp(y, yr, xr_); x = a0 + (np.array(l['x']) / CH.GAUGE + 0.5) * (b0 - a0)
            col = (255, 160, 0) if l['src'] == 'seed' else (0, 140, 255)
            for p in range(len(x) - 1): cv2.line(o, (int(x[p]), int(y[p])), (int(x[p + 1]), int(y[p + 1])), col, 2)
        odo = fr['odo']; pa = sw['points_at']
        for key in ('s0', 's1'):
            hrow(o, geo, sw[key] - odo, (255, 255, 255), True, 'label %s %s' % ('tips' if key == pa else 'clear', key))
        for q in A.spans():
            if q['s0'] - 60 < sw['s1'] and q['s1'] + 60 > sw['s0']:
                t = q[q['points']]; c = q['s1' if q['points'] == 's0' else 's0']; hrow(o, geo, t - odo, (0, 255, 255), False, 'START %.0f' % t); hrow(o, geo, c - odo, (255, 0, 255), False, 'END %.0f' % c)
        cv2.putText(o, '%s | %s | odo %.0f | label %s-%s tips at %s | rails %.0f / %.0f m' % (pkn, sw['name'][:40], odo, sw['s0'], sw['s1'], pa, R[0]['z_far'], R[1]['z_far']), (8, 22), 0, 0.6, (255, 255, 255), 2)
        panels.append(cv2.resize(o, (960, 540))); print(a, 'spans', [(q['s0'], q['s1'], q['points'], q['looks']) for q in A.spans()], flush=True)
    while len(panels) % 2: panels.append(np.zeros_like(panels[0]))
    cv2.imwrite(outp, np.vstack([np.hstack(panels[i:i + 2]) for i in range(0, len(panels), 2)]), [cv2.IMWRITE_JPEG_QUALITY, 82])
