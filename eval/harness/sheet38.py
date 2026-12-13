"""contact sheet with a distance grid in LINE coordinates (odometer m): python sheet38.py SPANLOG PACKAGE OUT.jpg odo1,odo2,..."""
import json, os, sys, cv2, numpy as np
log, pkn, out, odos = sys.argv[1:5]
pk = json.load(open(os.path.join(os.environ['HARNESS_DATA'], 'packages', pkn + '.json'))); FTH = pk.get('geometry', {}).get('F_TIMES_H', 10572.0); UVP = pk.get('geometry', {}).get('U_VP', 670.0)
L = [json.loads(l) for l in open(log)]; F = pk['frames']; panels = []
for o in map(float, odos.split(',')):
    e = min(L, key=lambda e: abs(e['odo'] - o)); f = F[e['k']]; im = cv2.imread(f['img']); vh = e['vh']; odo = e['odo']
    y0 = int(vh - 8); x0 = int(UVP - 330); crop = im[y0:y0 + 335, max(0, x0):x0 + 660].copy(); S = 1.5; crop = cv2.resize(crop, None, fx=S, fy=S, interpolation=cv2.INTER_CUBIC)
    s = (int(odo + 32) // 10 + 1) * 10
    while s - odo < 420:
        z = s - odo; step = 10 if z < 160 else 20 if z < 260 else 50
        if s % step == 0:
            y = int((vh + FTH / z - y0) * S)
            cv2.line(crop, (0, y), (150, y), (0, 255, 255), 1); cv2.line(crop, (crop.shape[1] - 60, y), (crop.shape[1], y), (0, 255, 255), 1)
            if z < 160 or s % 50 == 0: cv2.putText(crop, '%d' % s, (152, y + 4), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (0, 255, 255), 1, cv2.LINE_AA)
        s += 10
    cv2.putText(crop, '%s k=%d src=%s odo=%.0f' % (pkn, e['k'], f.get('src'), odo), (8, 16), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 2, cv2.LINE_AA); panels.append(crop)
if len(panels) % 2: panels.append(np.zeros_like(panels[0]))
cv2.imwrite(out, np.vstack([np.hstack(panels[i:i + 2]) for i in range(0, len(panels), 2)]), [cv2.IMWRITE_JPEG_QUALITY, 88])
