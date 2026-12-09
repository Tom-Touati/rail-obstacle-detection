"""Manual labelling aid: crop a frame region, upscale 2x, draw a row ruler so foot rows can be read by eye."""
import sys, os, csv, cv2, numpy as np
PKG = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
frames = {int(r['index']): r['file'] for r in csv.DictReader(open(os.path.join(PKG, 'frames.csv')))}
out, idx, box = sys.argv[1], [int(x) for x in sys.argv[2].split(',')], [int(x) for x in sys.argv[3].split(',')]
y0, y1, x0, x1 = box
tiles = []
for i in idx:
    im = cv2.imread(os.path.join(PKG, frames[i]))[y0:y1, x0:x1]
    im = cv2.resize(im, None, fx=2, fy=2, interpolation=cv2.INTER_NEAREST)
    for y in range(y0 - y0 % 5, y1, 5):
        yy = (y - y0) * 2
        L = 30 if y % 50 == 0 else (16 if y % 10 == 0 else 6)
        cv2.line(im, (0, yy), (L, yy), (0, 0, 255), 1)
        if y % 10 == 0:
            cv2.putText(im, str(y), (32, yy + 4), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 0, 255), 1)
    cv2.putText(im, f'frame {i}', (60, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 0), 2)
    tiles.append(im)
cv2.imwrite(out, np.hstack(tiles)); print('wrote', out)
