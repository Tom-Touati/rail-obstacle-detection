"""Zoomed sheet of wrong answers for looking: python errors.py n2_set.pkl n2_extra.pkl all_meta.pkl feats extra_feats table.json "<option>" dev|train|check|on_track|pasted out.jpg [n]
dev and train use the leave-one-place-out answers, on_track (the 7 real objects) the leave-one-recording-out answers. Upper tile: what the model got (3 person heights); lower: segmenter groups (red person, yellow pole or sign, blue other thing, green vehicle).
One crop per physical object, most confident wrong answer first."""
import pickle, re, sys
import cv2, numpy as np
import score as S
sa, sb, meta, fa, fb, tj, opt, sp, out = sys.argv[1:10]; n = int(sys.argv[10]) if len(sys.argv) > 10 else 30
D = S.Data(meta, fa if fa == fb else sys.argv[4] + '_all'); PX = [s['patches'][0] for f in (sa, sb) for s in pickle.load(open(f, 'rb'))]; gs = []
for f, off in ((fa, 0), (fb, len(pickle.load(open('n2_meta.pkl', 'rb'))))):
    ix = np.load(f'{f}/index.npy'); gs.append((np.load(f'{f}/m2f_groups.npy', mmap_mode='r'), {int(i) + off: k for k, i in enumerate(ix[ix[:, 2] == 0, 0])}))
grp = lambda i: next(g[d[i]] for g, d in gs if i in d)
p = np.load(tj.replace('.json', {'check': '_p.npz', 'pasted': '_p.npz', 'on_track': '_loro.npz'}.get(sp, '_lopo.npz')))[re.sub(r'\W+', '_', opt)]; P3 = S.three(p); Y = S.Y3[D.y]; sel = {'on_track': D.real_on, 'pasted': D.pasted & (D.split == 'check')}.get(sp, (D.split == sp) & ~D.pasted)
m = np.where(sel & D.now & D.up & np.isin(D.size, S.SMALL) & (Y >= 0) & (P3.argmax(1) != Y))[0]
tot = np.bincount(Y[m], minlength=3); m = m[np.argsort(-P3[m].max(1))]; seen, pick = set(), []
for k in m:
    if D.obj[k] not in seen:
        seen.add(D.obj[k]); pick.append(k)
order = [x for t in zip(*[(lambda q: q + [None] * (n - len(q)))([k for k in pick if Y[k] == c][:n]) for c in range(3)]) for x in t if x is not None][:n]; T = []; N = ['person', 'object', 'nothing']; C = np.array([(0, 0, 255), (0, 255, 255), (255, 128, 0), (0, 255, 0)], float)
for i, k in enumerate(order):
    s = D.S[D.i[k]]; hp = s['size']; h = 1.5 * hp; A = lambda o: np.float64([[200 / (2 * h), 0, -(80 - h) * 200 / (2 * h)], [0, 200 / (2 * h), -(110 - 2 * hp) * 200 / (2 * h)]]); im = cv2.warpAffine(PX[D.i[k]], A(0), (200, 200), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT_101)
    g = np.pad(np.array(grp(int(D.i[k]))).astype(np.float32), ((0, 0), (40, 24), (32, 32))); g = np.stack([cv2.warpAffine(x, A(0), (200, 200), flags=cv2.INTER_LINEAR) for x in g]); a = np.clip(g.sum(0), 0, 1)[..., None] * .55; ov = (im * (1 - a) + a * C[g.argmax(0)]).astype(np.uint8)
    cv2.line(ov, (90, 133), (110, 133), (255, 255, 255), 1); b = np.zeros((40, 200, 3), np.uint8); cv2.putText(b, f'{i + 1}: {s["cls"]} {hp}px {s["place"][-7:]}', (2, 12), 0, .38, (255, 255, 255), 1); cv2.putText(b, f'said {N[P3[k].argmax()]} {100 * P3[k].max():.0f}% {s["obj"].split("/")[-1][:12]}', (2, 28), 0, .38, (80, 200, 255), 1); T.append(np.vstack([b, im, ov]))
while len(T) % 9:
    T.append(np.zeros_like(T[0]))
cv2.imwrite(out, np.vstack([np.hstack(T[i:i + 9]) for i in range(0, len(T), 9)]), [1, 90]); print('wrong crops by true class (person, object, nothing):', tot, 'distinct objects', len(pick))
