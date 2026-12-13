"""Picture of excess.py on single frames: for each item (pkg, line position, title) the frame whose range to that position is closest to 50 m
(30-120 m), cropped around our track (rows 25-200 m), expected band (|x| <= BAND) in green, excess of the filled component in red, the accumulated
piece's numbers written. python excess_draw.py <items json> <span_d0 dir> <package dir> <exc dir> <out jpg>"""
import json, sys, os, runpy, numpy as np, cv2
IT, LD, PD, XD, OUT = sys.argv[1:6]; items = json.load(open(IT, encoding='utf-8')); tiles = []; here = os.path.dirname(os.path.abspath(__file__))
for it in items:
    pkn, x = it['pk'], it['s']; argv = sys.argv; sys.argv = ['x', pkn, os.path.join(LD, 'span_d0_%s.jsonl' % pkn), os.path.join(PD, pkn + '.json'), 'none.json']
    G = runpy.run_path(os.path.join(here, 'excess.py'), run_name='excess'); sys.argv = argv
    L = [json.loads(l) for l in open(os.path.join(LD, 'span_d0_%s.jsonl' % pkn), encoding='utf-8')]
    c = [(abs((x - e['odo']) - 50), e) for e in L if 30 <= x - e['odo'] <= 120]
    r = None
    for _, e in sorted(c, key=lambda t: t[0]):
        r = G['picture'](e)
        if r is not None: break
    if r is None: continue
    vv, z, ds, d, comp, exc, cc, ppm = r; img = cv2.imread(G['fr'][e['i']]['img']).astype(np.float32)
    band = comp & (d <= G['BAND']); ov = img.copy()
    ov[vv[:, None].repeat(img.shape[1], 1)[band], np.nonzero(band)[1]] = (0, 200, 0)
    ov[vv[:, None].repeat(img.shape[1], 1)[exc], np.nonzero(exc)[1]] = (0, 0, 255)
    img = (0.55 * img + 0.45 * ov).astype(np.uint8)
    vx = int(G['picture'] and (e['vh'] + G['FH'] / (x - e['odo']))); cv2.line(img, (0, vx), (img.shape[1], vx), (255, 255, 0), 1)
    sel = (z >= 25) & (z <= 200); v0, v1 = int(vv[sel].min()), int(vv[sel].max()); u = float(np.median(cc[sel])); hw = (v1 - v0) * 0.9
    crop = img[max(0, v0 - 20):v1 + 1, int(max(0, u - hw)):int(min(img.shape[1], u + hw))]
    crop = cv2.resize(crop, (440, int(440 * crop.shape[0] / crop.shape[1])))
    crop = cv2.copyMakeBorder(crop, 0, max(0, 300 - crop.shape[0]) + 52, 0, 0, cv2.BORDER_CONSTANT, value=(255, 255, 255))[:352]
    cv2.putText(crop, it['title'][:58], (3, 318), 0, 0.42, (0, 0, 0), 1); cv2.putText(crop, it['info'][:62] + f"  r={x - e['odo']:.0f}m", (3, 340), 0, 0.38, (0, 0, 0), 1)
    tiles.append(crop)
while len(tiles) % 3: tiles.append(np.full_like(tiles[0], 255))
cv2.imwrite(OUT, np.vstack([np.hstack(tiles[i:i + 3]) for i in range(0, len(tiles), 3)]), [cv2.IMWRITE_JPEG_QUALITY, 88])
print(len(tiles), 'tiles')
