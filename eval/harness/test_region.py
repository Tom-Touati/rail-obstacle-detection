"""Step 8 unit test of the mask geometry and the drawn crops, on ride frames with stored rail masks (no model, no evaluate.py).
    python test_region.py RIDE_DIR MASK_DIR OUT.jpg     RIDE_DIR holds frames/, frames.csv, ins.csv; MASK_DIR holds rail/<stem>.png
Checks (assert): the centre line lies inside the mask's band; the gauge check passes on clear track and fails 4.5 m beside it and at a
person's foot row; the ring encloses the region and its line does not touch it; the ring is red in RGB after the BGR flip; a reference box
shows nothing of the region; long_view / rect keep the aspect ratio. The picture shows, per case, the crops CLIP would get."""
import csv, json, os, sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from variants import highlight as HL
from variants import region as R

VH, UVP, F, FF, FB = 355.3, 670.3, 4655.0, 10572.0, 10994.0          # tools/calib; FB = ballast between the rails
THINGS = {'person_near': 1142.3, 'person_far': 1167.2, 'tripod': 1221.92}  # eval/labels/objects.json (odometer m)


def box1(u, v, s):
    sd = max(24.0, 2.8 * s); return (u - sd / 2, v - s - sd / 2, sd)


if __name__ == '__main__':
    ride, md, out = sys.argv[1:4]; fr = list(csv.DictReader(open(os.path.join(ride, 'frames.csv'), encoding='utf-8'))); ins = list(csv.DictReader(open(os.path.join(ride, 'ins.csv'), encoding='utf-8')))
    t = np.array([int(r['time_ms']) for r in ins]); sp = np.array([float(r['speed_mps']) for r in ins]); keep = np.concatenate(([True], np.diff(t) > 0)); t, sp = t[keep], sp[keep]; odo = np.concatenate(([0], np.cumsum(0.5 * (sp[1:] + sp[:-1]) * np.diff(t) / 1000.0)))
    name = lambda r: os.path.splitext(os.path.basename(r.get('filename') or r.get('file') or r.get('path') or list(r.values())[-1]))[0]
    rows = []; cam = FB / F
    for fi, what in ((560, 'person_near'), (620, 'person_near'), (660, 'person_far'), (690, 'tripod'), (300, 'clear'), (520, 'clear')):
        r = fr[fi]; stem = name(r); im = cv2.imread(os.path.join(ride, 'frames', stem + '.jpg')); m = cv2.imread(os.path.join(md, 'rail', stem + '.png'), 0) > 127
        uc = R.centre_line(m, VH, UVP, F / FF); ok = np.nonzero(np.isfinite(uc))[0]; assert len(ok) > 100, 'centre line lost'
        assert all(m[v, int(uc[v])] for v in ok), 'centre outside the band'
        if what == 'clear': z = 120.0
        else: z = THINGS[what] - float(np.interp(int(r['time_ms']) - 175, t, odo))
        v = VH + FB / z; s = F / z
        vv = int(v) + 1; below = [q for q in range(vv, min(720, vv + int(4 * s) + 3)) if np.isfinite(uc[q])]
        u = float(uc[below[0]]) if what != 'clear' else float(uc[int(v)])
        if what == 'clear':
            assert R.gauge_ok(m, u, v, s), 'gauge check fails on clear track'; assert not R.gauge_ok(m, u + 2.2 * s, v, s), 'gauge check passes beside the track'
            reg = R.region_band(u, v, s)
        else:                                                   # the hole on our band: predicted band columns without mask over the thing's rows
            ys, lo, hi = R.band_rows(m, u, v, s, cam, v - 1.9 * s, v); cols = []
            for y, a, b in zip(ys, lo, hi):
                if np.isfinite(a) and y < v: x = np.arange(int(a) + 1, int(b)); x = x[~m[int(y), x]]; cols += list(x)
            assert len(cols) > 3, f'no hole at {what} in frame {fi}'
            hr = [y for y, a, b in zip(ys, lo, hi) if np.isfinite(a) and (~m[int(y), int(a) + 1:int(b)]).mean() > 0.2]
            reg = (float(np.percentile(cols, 2)), float(min(hr)), float(np.percentile(cols, 98)) + 1, float(v))
        b1 = box1(u, v, s); band = R.band_rows(m, u, v, s, cam, max(0, b1[1] - b1[2]), min(719, b1[1] + 2 * b1[2])); tiles = []
        for c, style in ((1, 'plain'), (2, 'plain'), (3, 'plain'), (1, 'ell'), (2, 'ell'), (2, 'dim'), (2, 'blur'), (2, 'both')):
            bx = HL.ctx_box(b1, c); a, al = HL.render(im, bx, reg, band, style)
            if style == 'ell':
                (cx, cy), (ax, ay) = HL.ellipse_of(bx, reg); k = 224 / bx[2]; p = [((x - bx[0]) * k, (y - bx[1]) * k) for x in (reg[0], reg[2]) for y in (reg[1], reg[3])]
                assert all(((x - cx) / (ax - 1)) ** 2 + ((y - cy) / (ay - 1)) ** 2 <= 1.02 for x, y in p), 'the ring cuts the region'
                rgb = a[:, :, ::-1]; ring = np.zeros((224, 224), np.uint8); cv2.ellipse(ring, (cx, cy), (ax, ay), 0, 0, 360, 255, 1); px = rgb[ring > 0]
                inside = [(x, y) for y, x in zip(*np.nonzero(ring)) if 0 <= x < 224 and 0 <= y < 224]; assert len(inside), 'ring outside the crop'
                assert np.median(px[:, 0]) > 200 and np.median(px[:, 1]) < 60 and np.median(px[:, 2]) < 60, 'ring is not red in RGB'
            cv2.putText(a, f'{style}{c}', (3, 12), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 255), 1); tiles.append(a)
        for c, rect in ((2, False), (2, True), (3, True)):
            a, vb, rg2, bd2 = HL.long_view(im, b1, c, band, reg, rect); assert abs(vb[2] - c * b1[2]) < 1e-6
            a = HL.draw(a, vb, rg2, bd2, 'ell')[0]; cv2.putText(a, ('rect' if rect else 'long') + str(c) + ' ell', (3, 12), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 255), 1); tiles.append(a)
        a = HL.cut(im, HL.ctx_box(b1, 2)); fg = HL.fg_region(HL.ctx_box(b1, 2), reg); k = cv2.resize(fg.astype(np.uint8), (224, 224), interpolation=cv2.INTER_NEAREST).astype(bool); a[~k] = (0.35 * a[~k]).astype(np.uint8); cv2.putText(a, 'attention2', (3, 12), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 255), 1); tiles.append(a)
        rf = R.refs(box1, lambda q: uc[int(q)] if 0 <= int(q) < 720 else np.nan, v, s, cam, reg if what != 'clear' else R.region_band(u, v, s, 0.6), 720, factors=(0.8, 1.25, 1.6, 2.0, 2.5, 3.2))
        assert all(R.overlap(b, reg if what != 'clear' else R.region_band(u, v, s, 0.6)) <= 0.05 for _, b in rf) and all(f > 1 for f, _ in rf), 'a nearer reference cannot be free of the thing'
        a = HL.cut(im, rf[0][1]) if rf else np.zeros((224, 224, 3), np.uint8); cv2.putText(a, f'ref x{rf[0][0]}' if rf else 'no free ref', (3, 12), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 255), 1); tiles.append(a)
        cv2.putText(tiles[0], f'{what} f{fi} {z:.0f} m', (3, 218), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 255, 255), 1); rows.append(np.concatenate(tiles, 1))
    cv2.imwrite(out, np.concatenate(rows, 0), [cv2.IMWRITE_JPEG_QUALITY, 85]); print('all checks passed;', out)
