"""python eye2.py OUT_DIR MODEL PK:S:AHEAD ... : main-rail chaining (chain.py) on chosen pictures; picture with the masks, traced centre lines
(solid = mask, thin = filled gap), prompts (white) and branch runs (blue); printed: range reached per rail, iterations, seconds."""
import os, sys, time
import cv2, numpy as np
import common as C, chain as CH

if __name__ == '__main__':
    od, mid = sys.argv[1], sys.argv[2]; os.makedirs(od, exist_ok=True); sam = CH.Sam(mid)
    for a in sys.argv[3:]:
        pkn, s, ahead = a.split(':'); s = float(s); ahead = float(ahead); pk, g, L = C.load(pkn)
        e = min(L, key=lambda e: abs(e['odo'] + ahead - s)); bgr = cv2.imread(C.img_path(pk, e['k'])); H, W = bgr.shape[:2]
        geo = CH.Geo(g, e['vh'], H, W); gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY); T = CH.tophat(gray)
        t0 = time.time(); sam.set_image(bgr[:, :, ::-1].copy()); t1 = time.time()
        xl, xr, _, _ = C.rails_at(e, g, [geo.z(H - 12)]); pair, acc = CH.seed_pair(T, geo, 0.5 * (xl[0] + xr[0]), g['U_VP'])
        out = bgr.copy(); info = []
        if pair:
            for side, col in ((0, (0, 0, 255)), (1, (0, 255, 0))):
                r = CH.chain_rail(sam, T, geo, pair[side], pair[1 - side], g['U_VP'], side)
                if r['mask'] is not None: out[r['mask']] = (0.45 * np.array(col) + 0.55 * out[r['mask']]).astype(np.uint8)
                for y, x, f in zip(r['ys'], r['xs'], r['fill']): cv2.circle(out, (int(x), int(y)), 0 if f else 1, (255, 255, 255) if f else col, -1)
                for x, y in r['prompts']: cv2.circle(out, (int(x), int(y)), 4, (255, 255, 255), 1)
                for y, x, w in r['branches']: cv2.circle(out, (int(x), int(y)), 1, (255, 128, 0), -1)
                info.append('%s z_far %.0f it %d br %d' % ('LR'[side], r['z_far'], r['n_it'], len(r['branches'])))
        t2 = time.time()
        for zz in (50, 100, 150, 200, 300):
            y = int(geo.y(zz)); cv2.line(out, (0, y), (25, y), (0, 255, 255), 1); cv2.putText(out, str(zz), (28, y + 4), 0, 0.4, (0, 255, 255), 1)
        cv2.putText(out, '%s k=%d s=%.0f ahead=%.0f | %s | enc %.2fs chain %.2fs' % (pkn, e['k'], s, s - e['odo'], ' | '.join(info), t1 - t0, t2 - t1), (10, 22), 0, 0.6, (255, 255, 255), 2)
        # zoom of the far part (rows of 60-250 m) for looking
        y0, y1 = int(geo.y(250)), int(geo.y(45)); cx = int(np.mean(pair)) if pair else W // 2; x0 = int(np.clip(cx - 200, 0, W - 400))
        z = cv2.resize(out[y0:y1, x0:x0 + 400], None, fx=W / 400, fy=W / 400, interpolation=cv2.INTER_NEAREST)
        cv2.imwrite(os.path.join(od, 'c_%s_%d_%d.jpg' % (pkn, s, ahead)), np.vstack([out, z[:900]]), [cv2.IMWRITE_JPEG_QUALITY, 85])
        print(a, e['k'], pair, info, 'enc %.2f chain %.2f' % (t1 - t0, t2 - t1), flush=True)
