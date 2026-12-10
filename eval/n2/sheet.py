"""Contact sheet of the labelled objects (30 px versions) to check the labels by eye: python sheet.py n2_set.pkl out.jpg"""
import pickle, sys
import cv2, numpy as np
S = pickle.load(open(sys.argv[1], 'rb')); size = int(sys.argv[3]) if len(sys.argv) > 3 else 30; seen = set(); T = []
for c in ('pole', 'low', 'vehicle', 'person', 'nothing'):
    for s in S:
        if s['cls'] == c and s['size'] == size and s['obj'] not in seen and (c not in ('person', 'nothing') or hash(s['obj']) % 4 == 0):
            seen.add(s['obj']); p = s['patches'][0][110 - 2 * size:110 + size, 80 - int(1.5 * size):80 + int(1.5 * size)]; t = cv2.resize(p, (110, 110), interpolation=cv2.INTER_CUBIC)
            cv2.putText(t, f"{c[:3]} {s['place'][-6:]} {s['obj'].split('/')[-1][:9]}", (1, 8), 0, .28, (0, 255, 255), 1); T.append(t)
while len(T) % 17:
    T.append(T[0] * 0)
cv2.imwrite(sys.argv[2], np.vstack([np.hstack(T[i:i + 17]) for i in range(0, len(T), 17)]), [1, 88]); print(len(T))
