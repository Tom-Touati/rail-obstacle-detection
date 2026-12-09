"""RailGoerl24 (DZSF / TU Dresden, TUEV SUED Rail test site, 2024; CC0): segmenter person recall in staged rail
scenes (persons standing / crouching / lying on and beside the track at 10, 40, 80 m, children, groups, backlight,
costumes, hi-vis vests, objects on the track). Held-out: nothing here was used to choose anything.

Frames are Full HD; they are resized to 1280x720 (the solution's input size) and boxes scaled by 2/3. The lens is not
published, so results are reported per box height in pixels (what the camera stage depends on) and per scenario.

    python eval/external/railgoerl_eval.py prep <extracted root> <out dir> [every]
    (segment <out dir>/frames with tools/rails/segment_rails.py -> <out dir>/seg)
    python eval/external/railgoerl_eval.py eval <out dir>
"""
import glob, json, os, re, sys
import xml.etree.ElementTree as ET
import cv2, numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, 'solution'))
PERSONS = (19, 20, 21, 22)          # Mapillary Vistas person / bicyclist / motorcyclist / other rider (solution/camera.py)
S = 1280 / 1920


def tags(scen):
    s = scen.lower(); t = []
    m = re.search(r'(?:nsz2?_?|crossing_|hockend_)(10|40|80)', s)
    t.append('dmix' if 'und' in s else 'd' + m.group(1) if m else 'd?')
    for key, words in (('lying', ('liegend',)), ('crouching', ('hockend',)), ('children', ('kinder', 'kleinkind')),
                       ('backlight', ('gegenlicht',)), ('group', ('gruppe',)), ('costume', ('karneval', 'umhang')),
                       ('hivis', ('warnwesten',)), ('objects', ('gegenstaende',)), ('train_moving', ('fahrt', 'vorbeifahren')),
                       ('crossing', ('crossing',)), ('beside_track', ('nebengleis',))):
        if any(w in s for w in words):
            t.append(key)
    return t


def prep(src, out, every=2):
    os.makedirs(os.path.join(out, 'frames'), exist_ok=True)
    truth = []
    scen_dirs = sorted(d for d in glob.glob(os.path.join(src, 'annots', '*', '*.mp4')) if os.path.isdir(d))
    for si, d in enumerate(scen_dirs):
        scen = os.path.basename(d)[:-4]
        xmls = sorted(glob.glob(os.path.join(d, '*.xml')))[::every]
        for x in xmls:
            r = ET.parse(x).getroot()
            fn = r.findtext('filename')
            img_p = os.path.join(src, 'imgs', os.path.basename(os.path.dirname(d)), os.path.basename(d), fn)
            if not os.path.exists(img_p):
                continue
            boxes = []
            for o in r.iter('object'):
                name = o.findtext('classes/name') or o.findtext('name')
                b = o.find('bndbox')
                xy = [float(b.findtext(k)) * S for k in ('xmin', 'ymin', 'xmax', 'ymax')]
                boxes.append(dict(cls=name, box=xy, truncated=o.findtext('truncated') == '1'))
            stem = f'{si:02d}_{os.path.splitext(fn)[0][-8:]}'
            img = cv2.imread(img_p)
            cv2.imwrite(os.path.join(out, 'frames', stem + '.jpg'), cv2.resize(img, (1280, 720), interpolation=cv2.INTER_AREA),
                        [cv2.IMWRITE_JPEG_QUALITY, 92])
            truth.append(dict(stem=stem, scenario=scen, tags=tags(scen), boxes=boxes))
    json.dump(truth, open(os.path.join(out, 'truth.json'), 'w', encoding='utf-8'), indent=0)
    print(f'{len(truth)} frames, {sum(len(t["boxes"]) for t in truth)} boxes, {len(scen_dirs)} scenarios -> {out}')


def evaluate(out):
    truth = json.load(open(os.path.join(out, 'truth.json'), encoding='utf-8'))
    lut = np.zeros(256, bool); lut[list(PERSONS)] = True
    recs, fps, nfr = [], [], 0
    for t in truth:
        lab = cv2.imread(os.path.join(out, 'seg', 'labels', t['stem'] + '.png'), cv2.IMREAD_UNCHANGED)
        if lab is None:
            continue
        nfr += 1
        pm = lut[lab]
        n, cc, st, _ = cv2.connectedComponentsWithStats(pm.astype(np.uint8), 8)
        hit = set()
        for b in t['boxes']:
            if b['cls'] != 'person':
                continue
            x0, y0, x1, y1 = [int(round(v)) for v in b['box']]
            x0, y0, x1, y1 = max(0, x0), max(0, y0), min(1280, x1), min(720, y1)
            if x1 - x0 < 1 or y1 - y0 < 2:
                continue
            sub = pm[y0:y1, x0:x1]
            hit |= set(np.unique(cc[y0:y1, x0:x1][sub]).tolist())
            recs.append(dict(stem=t['stem'], scenario=t['scenario'], tags=t['tags'], h=y1 - y0, w=x1 - x0,
                             truncated=b['truncated'], cover=float(sub.any(1).mean()), cover_w=float(sub.any(0).mean())))
        for k in range(1, n):
            x, y, w, h, a = st[k]
            if h >= 14 and k not in hit:
                fps.append(dict(stem=t['stem'], scenario=t['scenario'], box=[int(x), int(y), int(x + w), int(y + h)]))
    json.dump(dict(recs=recs, fps=fps, frames=nfr), open(os.path.join(out, 'eval.json'), 'w', encoding='utf-8'))
    # lying persons are wider than tall: use the larger of row / column coverage for them
    det = lambda r: max(r['cover'], r['cover_w'] if 'lying' in r['tags'] else 0) >= 0.5
    L = [f'RailGoerl24: {nfr} frames, {len(recs)} person boxes (resized to 1280x720)', '',
         '| box height px | n | recall (person pixels on >= 50 % of the box rows; lying: rows or columns) |', '|---|---|---|']
    for lo, hi in [(0, 14), (14, 30), (30, 60), (60, 120), (120, 2000)]:
        s = [r for r in recs if lo <= r['h'] < hi and not r['truncated']]
        if s:
            L.append(f'| {lo}-{hi} | {len(s)} | {np.mean([det(r) for r in s]):.2f} |')
    L += ['', '| scenario tag | n boxes (untruncated, >= 14 px) | recall | median box height px |', '|---|---|---|---|']
    for tg in sorted({x for r in recs for x in r['tags']}):
        s = [r for r in recs if tg in r['tags'] and not r['truncated'] and r['h'] >= 14]
        if s:
            L.append(f'| {tg} | {len(s)} | {np.mean([det(r) for r in s]):.2f} | {np.median([r["h"] for r in s]):.0f} |')
    L += ['', f'person blobs >= 14 px tall matching no annotated person: {len(fps)} in {nfr} frames '
              f'({len(fps) / max(1, nfr):.3f} per frame; the annotation is "partial", so some may be real people)']
    # annotated bicycles (the only annotated non-person objects): are they non-background for the solution?
    import camera
    bik = {}
    for t in truth:
        bs = [b for b in t['boxes'] if b['cls'] == 'bicycle']
        lab = cv2.imread(os.path.join(out, 'seg', 'labels', t['stem'] + '.png'), cv2.IMREAD_UNCHANGED) if bs else None
        if lab is None:
            continue
        thing = ~camera._bg_lut[lab]
        for b in bs:
            x0, y0, x1, y1 = [int(round(v)) for v in b['box']]
            sub = thing[max(0, y0):y1, max(0, x0):x1]
            if sub.size:
                rl = float((lab[max(0, y0):y1, max(0, x0):x1] == 12).mean())
                bik.setdefault(t['scenario'], []).append((sub.any(1).mean() >= 0.5, rl, y1 - y0))
    L += ['', '| bicycle scenario | n boxes | non-background on >= 50 % of box rows | mean share of box labelled Rail Track | median box height px |',
          '|---|---|---|---|---|']
    for sc, v in sorted(bik.items()):
        L.append(f'| {sc} | {len(v)} | {np.mean([a for a, _, _ in v]):.2f} | {np.mean([r for _, r, _ in v]):.2f} | {np.median([h for _, _, h in v]):.0f} |')
    txt = '\n'.join(L) + '\n'
    open(os.path.join(ROOT, 'eval', 'out', 'railgoerl24_summary.md'), 'w', encoding='utf-8').write(txt)
    print(txt)


if __name__ == '__main__':
    if sys.argv[1] == 'prep':
        prep(sys.argv[2], sys.argv[3], int(sys.argv[4]) if len(sys.argv) > 4 else 2)
    else:
        evaluate(sys.argv[2])
