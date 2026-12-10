"""Inputs for the external cue-table refit (eval/out/cue_refit_prereg.md section 2), run where RailGoerl24 lives.

  odd     the odd annotated frames (video frame index = 15 mod 30) of the clean scenarios, resized to 1280x720 exactly
          as eval/external/railgoerl_eval.py prep does (INTER_AREA, JPEG 92, stem '<prefix>_<frame:08d>'), plus their
          boxes (scaled by 2/3) -> <out>/odd/frames, <out>/odd/truth.json
  mosaic  n x n mosaics (n = 2, 3, 4) of consecutive stride-30 frames of one clean scenario; tile = frame resized to
          (1280 // n, 720 // n) with INTER_AREA, canvas 1280x720 black, JPEG 95 -> <out>/mosaic/frames,
          <out>/mosaic/meta.json (per mosaic: n, scenario, tiles [stem, x0, y0, w, h])

    python cue_refit_prep.py odd    <railgoerl24 raw root> <geometry json> <out>
    python cue_refit_prep.py mosaic <stride-30 frames dir> <truth.json> <geometry json> <out>
Then segment <out>/odd/frames and <out>/mosaic/frames with tools/rails/segment_rails.py.
"""
import glob, json, os, sys
import xml.etree.ElementTree as ET
import cv2, numpy as np

S = 1280 / 1920


def odd(raw, geo_p, out):
    geo = json.load(open(geo_p, encoding='utf-8'))['scenarios']
    os.makedirs(os.path.join(out, 'odd', 'frames'), exist_ok=True)
    truth = []
    for scen, g in sorted(geo.items()):
        if not g['clean']:
            continue
        d = glob.glob(os.path.join(raw, 'annots', '*', scen + '.mp4'))
        assert len(d) == 1, (scen, d)
        d = d[0]
        for x in sorted(glob.glob(os.path.join(d, '*.xml'))):
            r = ET.parse(x).getroot()
            fn = r.findtext('filename')
            idx = int(os.path.splitext(fn)[0][-8:])
            if idx % 30 != 15:
                continue
            img_p = os.path.join(raw, 'imgs', os.path.basename(os.path.dirname(d)), os.path.basename(d), fn)
            if not os.path.exists(img_p):
                continue
            boxes = []
            for o in r.iter('object'):
                name = o.findtext('classes/name') or o.findtext('name')
                b = o.find('bndbox')
                xy = [float(b.findtext(k)) * S for k in ('xmin', 'ymin', 'xmax', 'ymax')]
                boxes.append(dict(cls=name, box=xy, truncated=o.findtext('truncated') == '1'))
            stem = f"{g['prefix']}_{idx:08d}"
            img = cv2.imread(img_p)
            cv2.imwrite(os.path.join(out, 'odd', 'frames', stem + '.jpg'),
                        cv2.resize(img, (1280, 720), interpolation=cv2.INTER_AREA), [cv2.IMWRITE_JPEG_QUALITY, 92])
            truth.append(dict(stem=stem, scenario=scen, boxes=boxes))
    json.dump(truth, open(os.path.join(out, 'odd', 'truth.json'), 'w', encoding='utf-8'), indent=0)
    print(f'{len(truth)} odd frames -> {out}/odd')


def mosaic(frames, truth_p, geo_p, out):
    geo = json.load(open(geo_p, encoding='utf-8'))['scenarios']
    truth = json.load(open(truth_p, encoding='utf-8'))
    os.makedirs(os.path.join(out, 'mosaic', 'frames'), exist_ok=True)
    by = {}
    for t in truth:
        if geo.get(t['scenario'], {}).get('clean'):
            by.setdefault(t['scenario'], []).append(t['stem'])
    meta = []
    for n in (2, 3, 4):
        tw, th = 1280 // n, 720 // n
        for scen, stems in sorted(by.items()):
            stems = sorted(stems)
            for k in range(0, len(stems), n * n):
                group = stems[k:k + n * n]
                canvas = np.zeros((720, 1280, 3), np.uint8)
                tiles = []
                for j, st in enumerate(group):
                    img = cv2.imread(os.path.join(frames, st + '.jpg'))
                    x0, y0 = (j % n) * tw, (j // n) * th
                    canvas[y0:y0 + th, x0:x0 + tw] = cv2.resize(img, (tw, th), interpolation=cv2.INTER_AREA)
                    tiles.append([st, x0, y0, tw, th])
                name = f"m{n}_{geo[scen]['prefix']}_{k // (n * n):04d}"
                cv2.imwrite(os.path.join(out, 'mosaic', 'frames', name + '.jpg'), canvas, [cv2.IMWRITE_JPEG_QUALITY, 95])
                meta.append(dict(name=name, n=n, scenario=scen, tiles=tiles))
    json.dump(meta, open(os.path.join(out, 'mosaic', 'meta.json'), 'w', encoding='utf-8'), indent=0)
    print(f'{len(meta)} mosaics -> {out}/mosaic')


if __name__ == '__main__':
    if sys.argv[1] == 'odd':
        odd(*sys.argv[2:5])
    else:
        mosaic(*sys.argv[2:6])
