"""python birdseye.py F_JSONL OUT.jpg K... : per picture, the SAM rail lines in track coordinates (across = m from our track centre, per row relative to
our two traced rails; up = range), own-mask lines orange, seed lines blue, our rails grey; this picture's switch spans (spans_sam.picture_spans)
as a green bar from START (tips) to END (clear)."""
import json, sys
import cv2, numpy as np
import spans_sam as SS

SX, SZ, X0, Z0, Z1 = 50, 3.0, 5.0, 20.0, 200.0
if __name__ == '__main__':
    F = {}
    for l in open(sys.argv[1], encoding='utf-8'):
        d = json.loads(l); F[d['k']] = d
    tiles = []
    for k in map(int, sys.argv[3:]):
        fr = F[min(F, key=lambda q: abs(q - k))]; Wd = int(2 * X0 * SX); Hd = int((Z1 - Z0) * SZ); im = np.full((Hd, Wd, 3), 30, np.uint8)
        P = lambda x, z: (int((x + X0) * SX), int(Hd - (z - Z0) * SZ))
        for zz in range(25, 200, 25): cv2.line(im, P(-X0, zz), P(X0, zz), (70, 70, 70), 1); cv2.putText(im, str(zz), P(-X0 + 0.05, zz + 1), 0, 0.35, (150, 150, 150), 1)
        for x in (-0.7175, 0.7175): cv2.line(im, P(x, Z0), P(x, Z1), (110, 110, 110), 1)
        for l in fr.get('lines', []):
            z = fr['z_near'] + np.array(l['ii']) * 0.25; x = np.array(l['x']); col = (0, 140, 255) if l['src'] == 'own' else (255, 160, 0)
            for a, b, c, d in zip(x[:-1], z[:-1], x[1:], z[1:]): cv2.line(im, P(a, b), P(c, d), col, 1)
        r = SS.picture_spans(fr)
        if r:
            for q in r[0]:
                za, zb = q['s0'] - fr['odo'], q['s1'] - fr['odo']; cv2.line(im, P(4.2, za), P(4.2, zb), (0, 255, 0), 3); zt = q[q['points']] - fr['odo']; cv2.circle(im, P(4.2, zt), 5, (0, 255, 255), -1)
        cv2.putText(im, 'k %d odo %.0f L %.0f R %.0f' % (fr['k'], fr['odo'], fr.get('zL', 0), fr.get('zR', 0)), (4, 14), 0, 0.4, (255, 255, 255), 1); tiles.append(im)
    rows = [np.hstack(tiles[i:i + 6] + [np.zeros_like(tiles[0])] * (6 - len(tiles[i:i + 6]))) for i in range(0, len(tiles), 6)]
    cv2.imwrite(sys.argv[2], np.vstack(rows))
