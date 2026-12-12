"""Step 8 picture: the crops CLIP gets INSIDE the system (ring from the hole's extent / the band stretch / the proposal).
    python dump8.py VARIANT OUT.jpg PACKAGE:first:count[:step] ...     (HARNESS_SET=real; plays each package from its start, no cache)
Every named row of the chosen pictures is one tile: package, picture, row id, the name it got and its confidence."""
import glob, os, sys, tempfile

import cv2
import numpy as np

import run as R

if __name__ == '__main__':
    v, out = sys.argv[1:3]; d = tempfile.mkdtemp(); os.environ['S8_DUMP'] = d; R.init(v); tiles = []
    for spec in sys.argv[3:]:
        q = spec.split(':'); pn, first, n = q[0], int(q[1]), int(q[2]); step = int(q[3]) if len(q) > 3 else 1
        for f in glob.glob(os.path.join(d, '*.jpg')): os.remove(f)
        res = R.play(pn, first, n, first); pk = R.pkg(pn)
        for k in range(0, n, step):
            fr = pk['frames'][first + k]; key = os.path.splitext(os.path.basename(fr['img']))[0]; rows = res[k][0]
            for r in rows:
                p = os.path.join(d, f"{key}_{r['id']}.jpg")
                if not os.path.exists(p): continue
                c = cv2.imread(p); cv2.putText(c, f"{pn} {fr['i']} {r['id']} {r['range_m']:.0f} m", (3, 12), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 255), 1); cv2.putText(c, f"{r['class']} {r['confidence']:.2f}", (3, 218), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 255, 255), 1); tiles.append(c)
    tiles += [np.zeros((224, 224, 3), np.uint8)] * (-len(tiles) % 8); cv2.imwrite(out, np.concatenate([np.concatenate(tiles[i:i + 8], 1) for i in range(0, len(tiles), 8)], 0), [cv2.IMWRITE_JPEG_QUALITY, 85]); print(len(tiles), 'tiles')
