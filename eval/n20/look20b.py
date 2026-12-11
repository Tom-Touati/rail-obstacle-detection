"""N20b look sheet: the true persons of the scenes as both networks see them. python look20b.py <solution> <pk dir> <crop cache> <n20 cache> out.png out.txt"""
import csv, glob, json, os, sys
import cv2
import numpy as np
sol, pk, cc, nc, o1, o2 = sys.argv[1:]; sys.path.insert(0, sol)
import params as P, tiny20  # noqa: E402
HK = P.F_PX * P.PERSON_H_M; W = [('scenA', 11, 600.), ('scenA', 12, 820.), ('scenB', 14, 780.), ('scenE', 27, 640.), ('scenF', 41, 766.9), ('scenF', 42, 593.5), ('scenG', 31, 560.), ('scenG', 33, 710.), ('scenI', 56, 800.)]; rows, txt = [], []
for s, tid, lab in W:
    c = np.load(f'{cc}/{s}.npz'); n = np.load(f'{nc}/{s}.npz'); i = np.where(c['track'] == tid)[0]
    if not len(i):
        txt.append(f'{s} track {tid}: no crops'); continue
    Z = c['z_cam'][i]; e = [tiny20.evidence(float(c['score'][j]), float(n['z'][j]), float(c['z_cam'][j])) for j in i]; t = np.array([x[0] for x in e]); v = c['term'][i] > 0
    for lo, hi in ((200, 300), (300, 450), (450, 700)):
        m = (Z >= lo) & (Z < hi)
        if m.any():
            txt.append(f'{s} {tid} {lo}-{hi} m, {int(m.sum())} crops: v25 step fires {100 * v[m].mean():.0f} %, v25 score median {np.median(c["score"][i][m]):.4f}, network z median {np.median(n["z"][i][m]):.2f} (level -0.22), evidence median {np.median(t[m]):.2f}, at least 1.0 in {100 * (t[m] >= 1).mean():.0f} %')
    fr = {int(r['time_ms']): f"{pk}/{s}/{r['file']}" for r in csv.DictReader(open(f'{pk}/{s}/frames.csv'))}; T = []
    for z in (650, 550, 480, 420, 350, 300, 250, 210):
        k = int(np.argmin(abs(Z - z))); j = i[k]; hp = HK / Z[k]; a = 170 / (3.5 * hp); im = cv2.warpAffine(cv2.imread(fr[int(c['time_ms'][j])]), np.float64([[a, 0, 85 - a * c['foot_u'][j]], [0, a, 119 - a * c['foot_v'][j]]]), (170, 170), flags=cv2.INTER_CUBIC); cv2.putText(im, f'{s[4:]}{tid} {Z[k]:.0f}m', (2, 12), 0, .4, (0, 255, 255), 1); cv2.putText(im, f'v25 {c["score"][j]:.3f} z {n["z"][j]:.1f} t {t[k]:.1f}', (2, 165), 0, .36, (255, 255, 255), 1); T.append(im)
    rows.append(np.hstack(T))
cv2.imwrite(o1, np.vstack(rows)); open(o2, 'w').write('\n'.join(txt)); print('\n'.join(txt))
