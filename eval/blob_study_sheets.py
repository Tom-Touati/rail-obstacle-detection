"""Visual check of the Part A frame types on the ride (prereg section 3): 12 random frames per type, with the rail mask
tinted and the corridor blobs (v16 components) boxed in green. Contact sheets are written next to the Part A file
(*.png is not tracked)."""
import csv, gzip, json, os, sys
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(__file__))
import blob_study as B
from camera import FrameView
import params as P
from PIL import Image

recs = B.smooth_types(json.load(gzip.open(os.path.join(B.OUT, 'frames_ride.json.gz'), 'rt', encoding='utf-8')))
fr = list(csv.DictReader(open(os.path.join(B.PKG, 'frames.csv'))))
rng = np.random.default_rng(1)
types = {'T': lambda r: r['type'] == 'T', 'S': lambda r: r['type'] == 'S', 'C*': lambda r: r['type'] == 'C' and not r['R'],
         'C+R': lambda r: r['type'] == 'C' and r['R']}
for name, f in types.items():
    pool = [r for r in recs if f(r)]
    pick = sorted(rng.choice(len(pool), min(12, len(pool)), replace=False))
    tiles = []
    for k in pick:
        r = pool[k]; row = fr[r['i']]
        stem = os.path.splitext(os.path.basename(row['file']))[0]
        im = cv2.imread(os.path.join(B.PKG, row['file']))
        lab = np.array(Image.open(os.path.join(B.PKG, 'tools/rails/seg_m2f/labels', stem + '.png')))
        rail = np.array(Image.open(os.path.join(B.PKG, 'tools/rails/seg_m2f/rail', stem + '.png')))
        v = FrameView(lab, rail)
        ov = im.copy(); ov[rail >= 128] = (0.5 * ov[rail >= 128] + 0.5 * np.array([0, 0, 255])).astype(np.uint8)
        for c in v._components():
            if c['Z'] < 1000:
                x0 = int(c['u'] - c['w'] / 2); cv2.rectangle(ov, (x0, c['top']), (x0 + int(c['w']), c['v']), (0, 255, 0), 2)
        t = cv2.resize(ov[250:720, 200:1100], (450, 235))
        cv2.putText(t, f"{r['i']} wf{r['wf_med']:.2f} S{r['S']} R{r['R']}", (4, 16), 0, 0.5, (0, 255, 255), 1)
        tiles.append(t)
    while len(tiles) % 4: tiles.append(np.zeros_like(tiles[0]))
    g = np.vstack([np.hstack(tiles[k:k + 4]) for k in range(0, len(tiles), 4)])
    cv2.imwrite(os.path.join(os.path.dirname(B.OUT), f'blob_study_sheet_{name.replace("*", "star").replace("+", "plus")}.png'), g)
    print(name, len(pool), [pool[k]['i'] for k in pick])
