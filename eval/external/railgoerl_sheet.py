"""Contact sheet for RailGoerl24: one frame per scenario (the middle annotated one), with
rail-track pixels (cyan tint), person pixels (magenta), annotated persons (green = found, red = missed, using
the rule in railgoerl_eval.py) and annotated bicycles (yellow).

    python eval/external/railgoerl_sheet.py <out dir> [scenario substring ...]
"""
import json, os, sys
import cv2, numpy as np

PERSONS = (19, 20, 21, 22)
RAIL = 12


def found(sub, lying):
    if sub.size == 0:
        return False
    c = sub.any(1).mean()
    if lying:
        c = max(c, sub.any(0).mean())
    return c >= 0.5


def tile(out, t):
    img = cv2.imread(os.path.join(out, 'frames', t['stem'] + '.jpg'))
    lab = cv2.imread(os.path.join(out, 'seg', 'labels', t['stem'] + '.png'), cv2.IMREAD_UNCHANGED)
    if img is None or lab is None:
        return None
    pm = np.isin(lab, PERSONS)
    img[lab == RAIL] = (0.6 * img[lab == RAIL] + 0.4 * np.array([255, 255, 0])).astype(np.uint8)
    img[pm] = (0.4 * img[pm] + 0.6 * np.array([255, 0, 255])).astype(np.uint8)
    for b in t['boxes']:
        x0, y0, x1, y1 = [int(round(v)) for v in b['box']]
        if b['cls'] == 'person':
            ok = found(pm[max(0, y0):y1, max(0, x0):x1], 'lying' in t['tags'])
            col = (0, 220, 0) if ok else (0, 0, 255)
        else:
            col = (0, 220, 255)
        cv2.rectangle(img, (x0, y0), (x1, y1), col, 2)
    cv2.putText(img, t['scenario'][:40], (10, 40), cv2.FONT_HERSHEY_SIMPLEX, 1.2, (255, 255, 255), 3)
    return cv2.resize(img, (640, 360), interpolation=cv2.INTER_AREA)


def main():
    out = sys.argv[1]
    keys = sys.argv[2:]
    truth = json.load(open(os.path.join(out, 'truth.json'), encoding='utf-8'))
    by = {}
    for t in truth:
        by.setdefault(t['scenario'], []).append(t)
    tiles = []
    for scen in sorted(by):
        if keys and not any(k.lower() in scen.lower() for k in keys):
            continue
        fr = by[scen]
        x = tile(out, fr[len(fr) // 2])
        if x is not None:
            tiles.append(x)
    cols = 4
    while len(tiles) % cols:
        tiles.append(np.zeros_like(tiles[0]))
    rows = [np.hstack(tiles[i:i + cols]) for i in range(0, len(tiles), cols)]
    name = 'sheet_' + ('_'.join(keys) if keys else 'all') + '.jpg'
    cv2.imwrite(os.path.join(out, name.replace(' ', '')), np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 85])
    print(os.path.join(out, name.replace(' ', '')), len(tiles), 'tiles')


if __name__ == '__main__':
    main()
