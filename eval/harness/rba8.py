"""Step 8.7 study: an 'unknown thing' score from the Mask2Former outputs we already compute (no new weights), inside our band only.
Per pixel (RbA, Nayal et al. 2023): pixel-class logits L_c = sum_q classlogit_qc * sigmoid(mask_q); rba = -sum_c tanh(L_c): high where no known
class claims the pixel. Also kept: 1 - max_c p_c (p = the segmenter's own per-pixel class probabilities) and 1 - p(rail) - p(next best ground
class) is not used. Same model, same 'band' path as segmenters.py (fp16, rows from 163 above the horizon down).
Per picture and row of our band (centre from region.centre_line, the inner 80 % of the band's width): row score = 90th percentile across the band.
Truth rows: a labelled non-person object's rows (foot row from its distance, its height), persons' rows from the truth boxes that touch the band.
    python rba8.py OUT_DIR PACKAGE...   -> OUT_DIR/rba8_<package>.npz (per picture: rows, scores, labels) and OUT_DIR/rba8_<package>.jpg (examples)
    python rba8.py OUT_DIR --table      -> AUC of object rows against all other band rows, per object and size bin; a blob detector
                                           (3 rows in a run above the level that 99.5 % of clear rows of the OTHER recordings stay under): share of
                                           pictures in which the object is found, false blobs per 100 pictures"""
import glob, json, os, sys

import cv2
import numpy as np

import calib8_set as S8
import segmenters as SG
from common import package
from variants import region as R
from variants.naming import sbin


class Seg(SG.Seg):
    def scores(self, img):
        """-> (rba, 1 - max p), float32 H x W (zeros above the band's first row)"""
        t = self.t; H, W = img.shape[:2]
        x = t.from_numpy(np.ascontiguousarray(img[:, :, ::-1])).to(self.dev).permute(2, 0, 1)[None].float()
        x = t.nn.functional.interpolate(x, size=(704, 1280), mode='bilinear', align_corners=False, antialias=True); pv = (x - self.mean) / self.std
        top = max(0, int(round((self.v_h - self.above) * 704 / H)) // 32 * 32); o0 = int(round(top * H / 704)); pv = pv[:, :, top:]
        with t.no_grad():
            out = self.model(pixel_values=pv.half()); cl = out.class_queries_logits.float()[0]
            m = t.nn.functional.interpolate(out.masks_queries_logits.half(), size=(H - o0, W), mode='bilinear', align_corners=False).sigmoid()[0].float()
            L = t.einsum('qc,qhw->chw', cl[:, :-1], m); rba = -t.tanh(L).sum(0)
            p = t.einsum('qc,qhw->chw', cl.softmax(-1)[:, :-1], m); un = 1 - p.max(0).values
        a = np.zeros((H, W), np.float32); b = np.zeros((H, W), np.float32); a[o0:] = rba.cpu().numpy(); b[o0:] = un.cpu().numpy(); return a, b


def run(pn, od, T):
    pk = package(pn); g = pk['geometry']; vh, F, FF = g['V_H'], g['F_PX'], g['F_FOOT']; S = Seg(**SG.CFGS['band'], v_h=vh, u_vp=g['U_VP']); out = []; tiles = []
    for f in pk['frames']:
        m = S8.mask_of(f['stem'])
        if m is None or not os.path.exists(f['img']): continue
        im = S8.read(f['img']); uc = R.centre_line(m, vh, g['U_VP'], F / FF); rba, un = S.scores(im); rows = []
        obj = [(o['name'], vh + FF / (o['s'] - f['odo']), o['h'] * F / (o['s'] - f['odo'])) for o in pk['objects'] if o['cls'] != 'person' and o.get('frames') and o['frames'][0] <= f['i'] <= o['frames'][1] and o['s'] - f['odo'] > 1]
        last = np.nan
        for v in range(int(vh) + 8, m.shape[0] - 2):
            u = uc[v]; s = F * (v - vh) / FF; wb = R.BAND_W * s
            if not np.isfinite(u): u = last                      # carried through a merged switch part / a hole
            if not np.isfinite(u) or wb < 6: continue
            last = u; a, b = int(max(0, u - 0.4 * wb)), int(min(m.shape[1], u + 0.4 * wb + 1))
            if b - a < 3: continue
            lab = next((n for n, vo, ho in obj if vo - max(ho, 3) <= v <= vo), None)
            if lab is None and any(q[1] <= v <= q[3] and min(q[2], b) > max(q[0], a) for q in T.get(f['stem'], [])): lab = 'person'
            rows.append((f['i'], v, round(s, 1), float(np.percentile(rba[v, a:b], 90)), float(np.percentile(un[v, a:b], 90)), lab or ''))
        out += rows
        if obj and len(tiles) < 12 and f['i'] % 6 == 0:          # example: picture | rba map (bright = unknown), around the object
            n, vo, ho = obj[0]; s = F * (vo - vh) / FF; uo = uc[min(m.shape[0] - 1, int(vo) + 2)]; uo = uo if np.isfinite(uo) else g['U_VP']; bx = S8.HL.ctx_box(S8.box1(uo, vo, s), 2)
            c = S8.HL.cut(im, bx); r8 = np.clip((rba - rba[int(vh) + 8:].min()) / max(1e-6, np.ptp(rba[int(vh) + 8:])) * 255, 0, 255).astype(np.uint8)
            h = cv2.applyColorMap(S8.HL.cut(cv2.cvtColor(r8, cv2.COLOR_GRAY2BGR), bx)[:, :, 0], cv2.COLORMAP_INFERNO); cv2.putText(c, f'{n} {f["i"]} s{s:.0f}', (3, 12), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 255), 1); tiles += [c, h]
    np.savez_compressed(os.path.join(od, f'rba8_{pn}.npz'), i=np.array([r[0] for r in out]), v=np.array([r[1] for r in out]), s=np.array([r[2] for r in out]), rba=np.array([r[3] for r in out], np.float32), un=np.array([r[4] for r in out], np.float32), lab=np.array([r[5] for r in out]))
    if tiles: tiles += [np.zeros_like(tiles[0])] * (-len(tiles) % 8); cv2.imwrite(os.path.join(od, f'rba8_{pn}.jpg'), np.concatenate([np.concatenate(tiles[k:k + 8], 1) for k in range(0, len(tiles), 8)], 0))


def blobs(i, v, hit):
    """runs of at least 3 hit rows in one picture -> [(picture, first row, last row)]"""
    out = []; k = 0
    while k < len(i):
        if hit[k]:
            j = k
            while j + 1 < len(i) and i[j + 1] == i[k] and v[j + 1] == v[j] + 1 and hit[j + 1]: j += 1
            if j - k + 1 >= 3: out.append((i[k], v[k], v[j]))
            k = j + 1
        else: k += 1
    return out


if __name__ == '__main__':
    od = sys.argv[1]; os.makedirs(od, exist_ok=True)
    if sys.argv[2] != '--table':
        import bench_naming as B
        from common import load
        T = {e['stem']: [b['box'] for b in e['boxes']] for e in load(B.RGT)}
        for pn in sys.argv[2:]: run(pn, od, T)
    import calib8_eval as C
    Z = {os.path.basename(p)[5:-4]: dict(np.load(p)) for p in sorted(glob.glob(os.path.join(od, 'rba8_*.npz')))}
    for key in ('rba', 'un'):
        print(f'\n== score: {key}')
        for pn, z in Z.items():
            oth = np.concatenate([q[key][q['lab'] == ''] for n, q in Z.items() if n != pn]); thr = float(np.quantile(oth, 0.995)); neg = z['lab'] == ''; hit = z[key] > thr
            bl = blobs(z['i'], z['v'], hit); npic = len(set(z['i'])); lab_at = {(a, b): l for a, b, l in zip(z['i'], z['v'], z['lab'])}
            false = [b for b in bl if all(lab_at.get((b[0], r), '') == '' for r in range(b[1], b[2] + 1))]
            print(f"{pn}: pictures {npic}, clear rows above the level {100 * hit[neg].mean():.2f} %, false blobs per 100 pictures {100 * len(false) / max(1, npic):.1f}")
            for t in sorted(set(z['lab']) - {'', 'person'}):
                for b in range(2, 6):
                    I = (z['lab'] == t) & (np.array([sbin(x) for x in z['s']]) == b)
                    if not I.any(): continue
                    pics = set(z['i'][I]); found = sum(any(bb[0] == p and lab_at.get((p, bb[1])) == t or bb[0] == p and lab_at.get((p, bb[2])) == t for bb in bl) for p in pics)
                    print(f"    {t:20s} bin {b}: rows {int(I.sum()):4d}  AUC {C.auc(z[key][I], z[key][neg])}  pictures found {found}/{len(pics)}")
