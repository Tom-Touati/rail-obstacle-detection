"""By-eye test: SAM 2.1 (image mode) prompted on our two rails near the bottom of the picture, full frame and a 4x zoomed far crop.
python sam_eye.py OUT_DIR MODEL PK:ODO_AHEAD_TARGET ...   e.g. x_rg13_A:245:60 = the frame where line metre 245 is 60 m ahead.
Writes OUT_DIR/eye_<pk>_<s>_<ahead>.jpg: left = full frame with the two rail masks (red = left rail object, green = right), right = zoomed far crop."""
import os, sys, time
import cv2, numpy as np, torch
from transformers import Sam2Model, Sam2Processor
import common as C

dev = 'cuda'


def masks_for(proc, model, rgb, objs):
    """objs: list of (points [[x,y]...], labels [...]) one per object; returns per object the best mask (by predicted IoU) as bool HxW and its score"""
    n = max(len(p) for p, _ in objs); pts = []; lab = []
    for p, l in objs:                                   # pad with label -10 (ignored point)
        pts.append([list(map(float, q)) for q in p] + [[0.0, 0.0]] * (n - len(p))); lab.append(list(l) + [-10] * (n - len(p)))
    inp = proc(images=rgb, input_points=[pts], input_labels=[lab], return_tensors='pt').to(dev)
    with torch.no_grad():
        out = model(**inp, multimask_output=True)
    m = proc.post_process_masks(out.pred_masks.cpu(), inp['original_sizes'])[0]          # objs x 3 x H x W
    s = out.iou_scores[0].float().cpu().numpy()                                             # objs x 3
    res = []
    for o in range(len(objs)):
        j = int(np.argmax(s[o])); res.append((m[o, j].numpy().astype(bool), float(s[o, j]), [m[o, q].numpy().astype(bool) for q in range(3)], s[o]))
    return res


def prompts(e, g, zs, H, W, sx=1.0, sy=1.0, ox=0.0, oy=0.0):
    xl, xr, v, _ = C.rails_at(e, g, zs); P = []
    for side in (0, 1):
        pos = [((x - ox) * sx, (y - oy) * sy) for x, y in zip(xl if side == 0 else xr, v)]
        neg = [(((a + b) / 2 - ox) * sx, (y - oy) * sy) for a, b, y in zip(xl, xr, v)]               # track centre (sleepers, ballast)
        other = [((x - ox) * sx, (y - oy) * sy) for x, y in zip(xr if side == 0 else xl, v)]           # the other rail
        P.append((pos + neg[:1] + other[:1], [1] * len(pos) + [0, 0]))
    return P


def overlay(bgr, res, alpha=0.55):
    o = bgr.copy()
    for (m, s, *_), col in zip(res, ((0, 0, 255), (0, 255, 0), (255, 0, 0))):
        o[m] = (alpha * np.array(col) + (1 - alpha) * o[m]).astype(np.uint8)
    return o


if __name__ == '__main__':
    od, mid = sys.argv[1], sys.argv[2]; os.makedirs(od, exist_ok=True)
    proc = Sam2Processor.from_pretrained(mid); model = Sam2Model.from_pretrained(mid).to(dev).eval()
    for a in sys.argv[3:]:
        pkn, s, ahead = a.split(':'); s = float(s); ahead = float(ahead); pk, g, L = C.load(pkn)
        e = min(L, key=lambda e: abs(e['odo'] + ahead - s)); bgr = cv2.imread(C.img_path(pk, e['k'])); H, W = bgr.shape[:2]; rgb = bgr[:, :, ::-1].copy()
        zb = g['F_TIMES_H'] / (H - 12 - e['vh'])                                            # range at 12 px above the bottom row
        t0 = time.time(); full = masks_for(proc, model, rgb, prompts(e, g, [zb, zb * 1.12], H, W)); t1 = time.time()
        # far crop: 100-300 m, 4x
        z0, z1 = 100.0, 300.0; xl, xr, v, _ = C.rails_at(e, g, [z0, 150.0, z1]); cx = 0.5 * (xl[1] + xr[1]); cw = 256; ch = int(v[0] - v[2]) + 40
        ox = int(np.clip(cx - cw / 2, 0, W - cw)); oy = int(np.clip(v[2] - 20, 0, H - ch)); crop = bgr[oy:oy + ch, ox:ox + cw]; Z = 4
        cz = cv2.resize(crop, None, fx=Z, fy=Z, interpolation=cv2.INTER_CUBIC)
        far = masks_for(proc, model, cz[:, :, ::-1].copy(), prompts(e, g, [z0 * 0.98, z0 * 1.08], H, W, Z, Z, ox, oy)); t2 = time.time()
        A = overlay(bgr, full); B = overlay(cz, far)
        for p, l in prompts(e, g, [zb, zb * 1.12], H, W):
            for (x, y), q in zip(p, l): cv2.circle(A, (int(x), int(y)), 5, (255, 255, 255) if q else (0, 0, 0), -1)
        cv2.rectangle(A, (ox, oy), (ox + cw, oy + ch), (255, 255, 0), 1)
        cv2.putText(A, '%s k=%d odo=%.0f s=%.0f ahead=%.0f  iou %.2f %.2f  %.2fs' % (pkn, e['k'], e['odo'], s, s - e['odo'], full[0][1], full[1][1], t1 - t0), (10, 30), 0, 0.8, (255, 255, 255), 2)
        B = cv2.resize(B, (W, int(B.shape[0] * W / B.shape[1])))
        cv2.imwrite(os.path.join(od, 'eye_%s_%d_%d.jpg' % (pkn, s, ahead)), np.vstack([A, B]), [cv2.IMWRITE_JPEG_QUALITY, 85])
        np.savez_compressed(os.path.join(od, 'eye_%s_%d_%d.npz' % (pkn, s, ahead)), full=np.stack([r[0] for r in full]), far=np.stack([r[0] for r in far]), crop=np.array([ox, oy, cw, ch, Z]))
        print(a, 'k', e['k'], 'iou full', [round(r[1], 2) for r in full], 'all3', [np.round(r[3], 2).tolist() for r in full], 'far', [round(r[1], 2) for r in far], '%.2fs %.2fs' % (t1 - t0, t2 - t1), flush=True)
