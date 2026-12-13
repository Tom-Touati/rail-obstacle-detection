"""Accumulated width profile (hinge_fit.py clean_acc: median full width minus the per-range median, per 1 m of line, looks at 20-60 m) per
recording with the labelled switches (yellow: blade-tip end T, other end O) and the accumulated elbows (red, n windows) and per-picture
cluster elbows (blue). python hinge_draw.py <tuning fit dir> <validation fit dir> <labels json> <out jpg>"""
import json, sys, os, numpy as np, cv2
TD, VD, LABP, OUT = sys.argv[1:5]; LAB = json.load(open(LABP, encoding='utf-8')); panels = []
for d_, p in [(TD, 'ride'), (TD, 'x_rg13_A'), (TD, 'x_rg55_A'), (VD, 'x_rg48_A'), (VD, 'x_rg54_A'), (VD, 'x_rg57a_A')]:
    A = json.load(open(os.path.join(d_, 'clean_acc', p + '.json'), encoding='utf-8')); C = json.load(open(os.path.join(d_, 'clean', p + '.json'), encoding='utf-8'))
    s, y = np.array(A['profile'][0], float), np.array(A['profile'][1], float); W, H = 1400, 200; im = np.full((H, W, 3), 255, np.uint8)
    sx = lambda v: int(10 + (v - s.min()) / max(1, np.ptp(s)) * (W - 20)); sy = lambda v: int(H - 30 - (np.clip(v, -1, 5) + 1) / 6 * (H - 50))
    cv2.line(im, (10, sy(0)), (W - 10, sy(0)), (200, 200, 200), 1)
    cv2.polylines(im, [np.array([(sx(a), sy(b)) for a, b in zip(s, y)], np.int32)], False, (0, 0, 0), 1)
    for sw in LAB.get(p, {}).get('switches', []):
        tip, oth = (sw['s0'], sw['s1']) if sw['points_at'] == 's0' else (sw['s1'], sw['s0'])
        cv2.line(im, (sx(tip), 15), (sx(tip), H - 25), (0, 200, 255), 2); cv2.putText(im, 'T', (sx(tip) + 2, 28), 0, 0.5, (0, 150, 255), 1)
        cv2.line(im, (sx(oth), 15), (sx(oth), H - 25), (0, 230, 255), 1); cv2.putText(im, 'O', (sx(oth) + 2, 28), 0, 0.5, (0, 150, 255), 1)
    for c in A['clusters']: cv2.circle(im, (sx(c['start']), sy(0)), 6, (0, 0, 255), 2)
    for c in C['clusters']: cv2.drawMarker(im, (sx(c['start']), sy(0) + 14), (255, 0, 0), cv2.MARKER_TRIANGLE_UP, 12, 2)
    for t in range(int(s.min() // 100 + 1) * 100, int(s.max()), 100): cv2.putText(im, str(t), (sx(t) - 12, H - 8), 0, 0.4, (90, 90, 90), 1)
    cv2.putText(im, f"{p}: width excess (m, -1..5) along the line; red = accumulated elbows, blue = per-picture elbows, yellow T/O = label", (10, 12), 0, 0.42, (0, 0, 0), 1)
    panels.append(im)
cv2.imwrite(OUT, np.vstack(panels), [cv2.IMWRITE_JPEG_QUALITY, 90]); print(len(panels))
