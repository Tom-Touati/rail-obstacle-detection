"""Contact sheet of samples (no scores). python eval/n6/sheet.py set.pkl out.png group split [n]"""
import os, pickle, sys
import cv2, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.dirname(HERE)]
from farcrop import crop
S = [s for s in pickle.load(open(sys.argv[1], 'rb')) if s['group'] == sys.argv[3] and s['split'] == sys.argv[4]]; n = int(sys.argv[5]) if len(sys.argv) > 5 else 60; src = sys.argv[6] if len(sys.argv) > 6 else None; S = [s for s in S if not src or s['src'] == src]
S = [S[i] for i in np.linspace(0, len(S) - 1, min(n, len(S))).astype(int)]; T = []
for s in S:
    x = cv2.resize(crop(s['frames'][0], s['M'][0], 'x4'), (192, 192), interpolation=cv2.INTER_AREA); cv2.putText(x, f"{s['name'].split('/')[0][-14:]} {s['Z']:.0f}", (2, 12), 0, .38, (0, 0, 255), 1); T.append(x)
while len(T) % 10: T.append(np.zeros_like(T[0]))
cv2.imwrite(sys.argv[2], np.vstack([np.hstack(T[i:i + 10]) for i in range(0, len(T), 10)]))
