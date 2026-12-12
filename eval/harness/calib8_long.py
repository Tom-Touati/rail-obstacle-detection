"""Step 8.2b (the user's idea): more RAIL context along the track, the focus still on the thing. Adds views to the set of calib8_set.py:
  long2 / long3      as wide as today's crop, 2 / 3 times as long along the track (before and beyond the thing), grey bars left and right
  rect2 / rect3      the same with the track straightened (every row shifted so that our band's centre runs up the middle)
  + focus            ..e = thin ring on the region, ..u = blurred outside band + region, ..m = class-token attention on the region
                     (rect2e, rect2u, rect2m, rect3m, long2m, long3m; region mode o, rect2m also b)
  tile3              three overlapping squares along the track (the thing's own, half a side nearer, half a side farther), embeddings
                     averaged with weights 2 : 1 : 1 (focus on the thing's tile); tile3m = the thing's tile with attention on the region
    python calib8_long.py DIR  -> DIR/calib8_long.npz, DIR/calib8_long.jpg (the crops CLIP gets)"""
import json, os, random, sys

import cv2
import numpy as np

import calib8_set as S8
from variants import highlight as HL

VIEWS = ['long2', 'long3', 'rect2', 'rect3', 'rect2e', 'rect2u', 'rect2m', 'rect2mb', 'rect3m', 'long2m', 'long3m', 'tile3', 'tile3m']


def crops(im, m, x):
    G = S8.geometry(x, m); b1 = G['b1']; out, fg = {}, {}
    for c in (2, 3):
        a, vb, reg, band = HL.long_view(im, b1, c, G['band'], G['ro']); out[f'long{c}'] = a; fg[f'long{c}m'] = HL.fg_region(vb, reg)
        a, vb, reg, band = HL.long_view(im, b1, c, G['band'], G['ro'], rect=True); out[f'rect{c}'] = a; fg[f'rect{c}m'] = HL.fg_region(vb, reg)
        if c == 2:
            out['rect2e'] = HL.draw(a, vb, reg, band, 'ell')[0]; out['rect2u'] = HL.draw(a, vb, reg, band, 'blur')[0]
            fg['rect2mb'] = HL.fg_region(vb, HL.long_view(im, b1, c, G['band'], G['rb'], rect=True)[2])
    T = HL.tiles(b1, G['band']); out['t0'] = HL.cut(im, T[0]); out['t1'] = HL.cut(im, T[1]); out['t2'] = HL.cut(im, T[2]); fg['tile3m'] = HL.fg_region(b1, G['ro'])
    return out, fg


if __name__ == '__main__':
    D = sys.argv[1]; S = json.load(open(os.path.join(D, 'calib8_meta.json'), encoding='utf-8')); rnd = random.Random(5); rows = []
    for pick in (lambda x: x['cat'] == 'positive' and x['cls'] != 'person' and x['assoc'] == 'band', lambda x: x['cat'] == 'positive' and x['cls'] == 'person' and x['assoc'] == 'band' and x['bin'] in (1, 2, 3), lambda x: x['cat'] == 'clear' and x['bin'] in (2, 3, 4), lambda x: x['cat'] == 'switch' and x['bin'] in (2, 3, 4)):
        P = [x for x in S if pick(x)]; rnd.shuffle(P)
        for x in P[:4]:
            out, fg = crops(S8.read(x['img']), S8.mask_of(x['stem']), x); t = []
            for c in ('long2', 'long3', 'rect2', 'rect3', 'rect2e', 'rect2u', 'rect2m', 'rect3m', 't0', 't1', 't2'):
                a = out[c[:5] if c[-1] == 'm' else c].copy()
                if c[-1] == 'm': k = cv2.resize(fg[c].astype(np.uint8), (224, 224), interpolation=cv2.INTER_NEAREST).astype(bool); a[~k] = (0.35 * a[~k]).astype(np.uint8)
                cv2.putText(a, c, (3, 12), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 255), 1); t.append(a)
            rows.append(np.concatenate(t, 1))
    cv2.imwrite(os.path.join(D, 'calib8_long.jpg'), np.concatenate(rows, 0), [cv2.IMWRITE_JPEG_QUALITY, 80])
    if len(sys.argv) > 2: sys.exit()
    from variants import naming as N
    from variants.veto import SWITCH, CROSS
    nm = N.Namer(res=1.0, fast=True, extra_bg=SWITCH + CROSS); E = {v: [] for v in VIEWS}; cur = (None, None, None); unit = lambda a: a / np.linalg.norm(a, axis=-1, keepdims=True)
    for i in range(0, len(S), 48):
        bat, fgs = {}, {}
        for x in S[i:i + 48]:
            if cur[0] != x['img']: cur = (x['img'], S8.read(x['img']), S8.mask_of(x['stem']))
            out, fg = crops(cur[1], cur[2], x)
            for k, c in out.items(): bat.setdefault(k, []).append(c)
            for k, a in fg.items(): fgs.setdefault(k, []).append(a)
        for v, ms in (('long2', ['long2m']), ('long3', ['long3m']), ('rect2', ['rect2m', 'rect2mb']), ('rect3', ['rect3m'])):
            e, mm, _ = HL.clip_full(nm, bat[v], [np.stack(fgs[k]) for k in ms]); E[v].append(e.astype(np.float16))
            for k, a in zip(ms, mm): E[k].append(a.astype(np.float16))
        for v in ('rect2e', 'rect2u'): E[v].append(nm.encode(bat[v]).astype(np.float16))
        e0, mm, _ = HL.clip_full(nm, bat['t0'], [np.stack(fgs['tile3m'])]); e1 = nm.encode(bat['t1']); e2 = nm.encode(bat['t2'])
        E['tile3'].append(unit(2 * e0 + e1 + e2).astype(np.float16)); E['tile3m'].append(unit(2 * mm[0] + e1 + e2).astype(np.float16))
        if i % 960 == 0: print(i, flush=True)
    np.savez_compressed(os.path.join(D, 'calib8_long.npz'), **{k: np.concatenate(v) for k, v in E.items()}); print('done')
