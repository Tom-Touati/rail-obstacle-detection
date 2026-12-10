"""Zoomed sheet of wrong answers (or of hard rows) for looking: python errors.py n2_set.pkl feats_dir table.json "<option>" dev|train|check out.jpg [n]
dev and train use the leave-one-place-out answers. Each tile: the crop the model got (3 person heights) and the whole mask colours under it. One crop per physical object, most confident wrong answer first."""
import sys
import cv2, numpy as np
import score as S
D = S.Data(sys.argv[1], sys.argv[2]); key = lambda k: k.replace(' ', '_').replace('+', 'a').replace(',', ''); sp = sys.argv[5]; n = int(sys.argv[7]) if len(sys.argv) > 7 else 30
p = np.load(sys.argv[3].replace('.json', '_p.npz' if sp == 'check' else '_lopo.npz'))[key(sys.argv[4])]; p = p if sp == 'check' else S.softmax(np.nan_to_num(p)); P3 = S.three(p); Y = S.Y3[D.y]; G = np.load(f'{sys.argv[2]}/m2f_groups.npy', mmap_mode='r'); gi = np.cumsum(D.flip == 0) - 1
m = np.where((D.split == sp) & D.now & D.up & np.isin(D.size, S.SMALL) & (Y >= 0) & (P3.argmax(1) != Y))[0]; tot = np.bincount(Y[m], minlength=3); m = m[np.argsort(-P3[m].max(1))]; seen, pick = set(), []
for k in m:
    if D.obj[k] not in seen:
        seen.add(D.obj[k]); pick.append(k)
order = [x for t in zip(*[(lambda q: q + [None] * (n - len(q)))([k for k in pick if Y[k] == c][:n]) for c in range(3)]) for x in t if x is not None][:n]; T = []; N = ['person', 'object', 'nothing']; C = np.array([(0, 0, 255), (0, 255, 255), (255, 128, 0), (0, 255, 0)], float)
for i, k in enumerate(order):
    s = D.S[D.i[k]]; hp = s['size']; h = 1.5 * hp; A = lambda o: np.float64([[200 / (2 * h), 0, -(80 - h) * 200 / (2 * h)], [0, 200 / (2 * h), -(110 - 2 * hp) * 200 / (2 * h)]]); im = cv2.warpAffine(s['patches'][0], A(0), (200, 200), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT_101)
    g = np.pad(np.array(G[gi[k]]).astype(np.float32), ((0, 0), (40, 24), (32, 32))); g = np.stack([cv2.warpAffine(x, A(0), (200, 200), flags=cv2.INTER_LINEAR) for x in g]); a = np.clip(g.sum(0), 0, 1)[..., None] * .55; ov = (im * (1 - a) + a * C[g.argmax(0)]).astype(np.uint8)
    cv2.line(ov, (90, 133), (110, 133), (255, 255, 255), 1); b = np.zeros((40, 200, 3), np.uint8); cv2.putText(b, f'{i + 1}: {s["cls"]} {hp}px {s["place"][-7:]}', (2, 12), 0, .38, (255, 255, 255), 1); cv2.putText(b, f'said {N[P3[k].argmax()]} {100 * P3[k].max():.0f}% {s["obj"].split("/")[-1][:12]}', (2, 28), 0, .38, (80, 200, 255), 1); T.append(np.vstack([b, im, ov]))
while len(T) % 9:
    T.append(np.zeros_like(T[0]))
cv2.imwrite(sys.argv[6], np.vstack([np.hstack(T[i:i + 9]) for i in range(0, len(T), 9)]), [1, 90]); print('wrong crops by true class (person, object, nothing):', tot, 'distinct objects', len(pick))
