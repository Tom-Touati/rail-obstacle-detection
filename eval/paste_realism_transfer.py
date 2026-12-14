"""Camera-transfer check of the chosen paste settings (prereg section 5): the settings were fitted on RailGoerl24; here the ride
camera's own real persons (person-label blobs of 20-100 px height in ride frames 640-776 = the labelled person_near / person_far;
IN-SAMPLE for those two people) are compared with pastes of the same size in clear ride frames (0-449) at the same image position.
Reports the median 10-90 % edge width and the inside/ring gradient ratio, real vs paste, per height band, and the ratio.
    python eval/paste_realism_transfer.py --main <home_assignment folder> --settings chosen.json
"""
import argparse, json, os, sys
import cv2, numpy as np
from PIL import Image
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import paste_real as PR, paste_realism_metrics as M

ap = argparse.ArgumentParser(); ap.add_argument('--main', required=True); ap.add_argument('--settings', required=True)
a = ap.parse_args()
sys.path.insert(0, os.path.join(a.main, 'eval'))
import inject_synth as IS, label_crops as LC   # noqa: E402
st = json.load(open(a.settings, encoding='utf-8'))
PERSON = (19, 20, 21, 22)
EW, GR = M.FEATURE_NAMES.index('edge_width'), M.FEATURE_NAMES.index('grad_ratio')


def cut(i, hint):
    img = cv2.imread(os.path.join(a.main, LC.frames[i][2]))
    lab = np.array(Image.open(os.path.join(IS.SEG, 'labels', IS.stem(i) + '.png')))
    return PR.make_cut(img, lab, [0, 0, 1280, 720])


rows = []
rng = np.random.default_rng(3)
cuts = []
for (i, u) in IS.FAR_CUTS:
    img = cv2.imread(os.path.join(a.main, LC.frames[i][2])); lab = np.array(Image.open(os.path.join(IS.SEG, 'labels', IS.stem(i) + '.png')))
    m = np.isin(lab, PERSON).astype(np.uint8); n, cc, sts, ce = cv2.connectedComponentsWithStats(m, 8)
    k = min((k for k in range(1, n) if sts[k][3] >= 60), key=lambda k: abs(ce[k][0] - u))
    x, y, w, h, _ = sts[k]
    cuts.append((img[y:y + h, x:x + w].copy(), (cc[y:y + h, x:x + w] == k).astype(np.uint8)))
for i in range(640, 777):
    img = cv2.imread(os.path.join(a.main, LC.frames[i][2])); lab = np.array(Image.open(os.path.join(IS.SEG, 'labels', IS.stem(i) + '.png')))
    m = np.isin(lab, PERSON).astype(np.uint8); n, cc, sts, ce = cv2.connectedComponentsWithStats(m, 8)
    for k in range(1, n):
        x, y, w, h, ar = sts[k]
        if 20 <= h <= 100 and w >= 4 and ar >= 40:
            host = cv2.imread(os.path.join(a.main, LC.frames[i % 450][2]))
            box = (x, y, x + w, y + h)
            real = M.features(img, box)
            ph = host.copy(); PR.paste_real(ph, cuts[k % 2], x + w / 2.0, y + h - 1.0, float(h), st, rng)
            rows.append((h, real[EW], M.features(ph, box)[EW], real[GR], M.features(ph, box)[GR]))
r = np.array(rows)
print(f'{len(r)} real ride person blobs (frames 640-776)')
print('| height px | n | edge width real | paste | ratio real/paste | grad ratio real | paste |\n|---|---|---|---|---|---|---|')
for lo, hi in ((20, 35), (35, 60), (60, 101)):
    s = (r[:, 0] >= lo) & (r[:, 0] < hi)
    if s.sum():
        e1, e2 = np.median(r[s, 1]), np.median(r[s, 2])
        print(f'| {lo}-{hi} | {s.sum()} | {e1:.2f} | {e2:.2f} | {e1 / e2:.2f} | {np.median(r[s, 3]):.2f} | {np.median(r[s, 4]):.2f} |')
s = np.ones(len(r), bool); e1, e2 = np.median(r[s, 1]), np.median(r[s, 2])
print(f'| all | {len(r)} | {e1:.2f} | {e2:.2f} | {e1 / e2:.2f} | {np.median(r[:, 3]):.2f} | {np.median(r[:, 4]):.2f} |')
