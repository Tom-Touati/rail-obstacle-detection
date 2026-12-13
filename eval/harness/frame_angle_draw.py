"""Picture of frame_angle.py: per labelled switch one picture (a member of the matched curve-mode cluster with the blade-tip end nearest 50 m
ahead, else any picture with a fit there, else the blade-tip end at ~50 m), cropped to rows 20-130 m. Green = expected band, red = excess of
the filled component; magenta = curve fit (circular diverging rail), cyan = line fit, through the fitted rows and extended to the touch (circle)
and end (square); yellow ticks = labelled blade-tip end (T) and other end (O); orange ticks = accumulated start / end of the cluster.
python frame_angle_draw.py <line dir> <curve dir> <labels json> <span_d0 dir> <package dir> <out jpg>"""
import json, sys, os, numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import frame_angle as FA
LDIR, CDIR, LABP, LOGD, PKD, OUT = sys.argv[1:7]; LAB = json.load(open(LABP, encoding='utf-8')); tiles = []
ITEMS = [(p, sw) for p in ['ride', 'x_rg13_A', 'x_rg48_A', 'x_rg54_A'] for sw in LAB[p]['switches']]
cache = {}
for p, sw in ITEMS:
    if p not in cache:
        logp = os.path.join(LOGD, 'span_d0_%s.jsonl' % p); G = FA.load(p, logp, os.path.join(PKD, p + '.json'))
        cache[p] = (G, [json.loads(l) for l in open(logp, encoding='utf-8')], json.load(open(os.path.join(LDIR, p + '.json'), encoding='utf-8')),
                    json.load(open(os.path.join(CDIR, p + '.json'), encoding='utf-8')))
    G, L, DL, DC = cache[p]; a, b = sw['s0'], sw['s1']; tip, oth = (a, b) if sw['points_at'] == 's0' else (b, a)
    cl = [c for c in DC['clusters'] if a - 15 <= c['start'] <= b + 15]; c = max(cl, key=lambda c: c['n']) if cl else None
    byi = {e['i']: e for e in L}
    if c: cand = [byi[m['i']] for m in c['members']]
    else:
        fi = {f['i'] for f in DC['fits'] + DL['fits'] if 'zt' in f and a - 30 <= f['odo'] + (f['z0'] + f['z1']) / 2 <= b + 30}
        cand = [byi[i] for i in fi] or [e for e in L if 20 <= tip - e['odo'] <= 130]
    if not cand: continue
    e = min(cand, key=lambda e: abs(tip - e['odo'] - 50)); r_ = G['picture'](e)
    if r_ is None: continue
    vv, z, ds, d, comp, exc, cc, ppm = r_; img = cv2.imread(G['fr'][e['i']]['img']).astype(np.float32); BAND = G['BAND']
    band = comp & (d <= BAND); ov = img.copy(); rows = vv[:, None].repeat(img.shape[1], 1)
    ov[rows[band], np.nonzero(band)[1]] = (0, 200, 0); ov[rows[exc], np.nonzero(exc)[1]] = (0, 0, 255); img = (0.55 * img + 0.45 * ov).astype(np.uint8)
    def uv(zq, xl):
        v = e['vh'] + G['FH'] / zq; k = np.clip(np.searchsorted(-z, -zq), 0, len(z) - 1); return int(cc[k] + xl * G['FP'] / zq), int(v)
    bins = np.arange(FA.Z0, FA.Z1 + FA.BIN, FA.BIN); info = []
    for D_, col, mode in ((DL, (255, 255, 0), 'line'), (DC, (255, 0, 255), 'curve')):
        for f in [f for f in D_['fits'] if f['i'] == e['i'] and 'zt' in f]:
            sd = f['side']; base = np.array(D_['base'][str(sd)])
            zs = np.linspace(max(15, min(f['z0'], f['zt'] if 15 < f['zt'] < 200 else f['z0'])), min(200, max(f['z1'], f['ze'] if 15 < f['ze'] < 200 else f['z1'])), 60)
            bz = base[np.clip(((zs - FA.Z0) // FA.BIN).astype(int), 0, len(base) - 1)]
            y = (f['b'] * zs + f['a']) ** 2 if mode == 'curve' else (f['a'] + f['b'] * zs - BAND)
            if mode == 'curve': y = np.where(np.sign(f['b']) * (zs - f['zt']) >= 0, y, 0)
            pts = np.array([uv(zq, sd * (BAND + bq + yq)) for zq, bq, yq in zip(zs, bz, y)], np.int32)
            cv2.polylines(img, [pts], False, col, 2 if f['ok'] else 1)
            if f['ok'] and 15 < f['zt'] < 200: cv2.circle(img, uv(f['zt'], sd * BAND), 6, col, 2)
            if f['ok'] and 15 < f['ze'] < 200: x_, y_ = uv(f['ze'], sd * FA.XEND); cv2.rectangle(img, (x_ - 5, y_ - 5), (x_ + 5, y_ + 5), col, 2)
            info.append(f"{mode[0]}{'+' if sd > 0 else '-'} {'ok' if f['ok'] else 'rej'} " + (f"R{f['R']:.0f}" if mode == 'curve' else f"1:{1 / max(abs(f['b']), 1e-3):.0f}") + f" T{e['odo'] + f['zt']:.0f}")
    for s_, col, t_ in [(tip, (0, 255, 255), 'T'), (oth, (0, 255, 255), 'O')] + ([(c['start'], (0, 140, 255), 's'), (c['end'], (0, 140, 255), 'e')] if c else []):
        zq = s_ - e['odo']
        if 20 <= zq <= 200: x_, y_ = uv(zq, 0); cv2.line(img, (x_ - 90, y_), (x_ + 90, y_), col, 1); cv2.putText(img, t_, (x_ + 92 if col[1] == 255 else x_ - 104, y_ + 4), 0, 0.5, col, 1)
    zsel = (z >= 20) & (z <= 130); v0, v1 = int(vv[zsel].min()), int(vv[zsel].max()); u = float(np.median(cc[zsel])); hw = max(120, (v1 - v0) * 1.1)
    crop = img[max(0, v0 - 15):v1 + 1, int(max(0, u - hw)):int(min(img.shape[1], u + hw))]
    sc = min(460 / crop.shape[1], 330 / crop.shape[0]); crop = cv2.resize(crop, (int(crop.shape[1] * sc), int(crop.shape[0] * sc)))
    crop = cv2.copyMakeBorder(crop, 0, 0, 0, 460 - crop.shape[1], cv2.BORDER_CONSTANT, value=(255, 255, 255))
    crop = cv2.copyMakeBorder(crop, 0, 330 - crop.shape[0] + 62, 0, 0, cv2.BORDER_CONSTANT, value=(255, 255, 255))
    cv2.putText(crop, f"{p} {sw['name'][:30]}  label tip {tip} other {oth}", (3, 346), 0, 0.4, (0, 0, 0), 1)
    acc = f"curve cluster start {c['start']:.0f} ({c['start'] - tip:+.0f}) end {c['end']:.0f} ({c['end'] - oth:+.0f}) n={c['n']}" if c else "curve: no cluster"
    cv2.putText(crop, acc + f"  frame odo {e['odo']:.0f}", (3, 364), 0, 0.38, (0, 0, 0), 1); cv2.putText(crop, "; ".join(info)[:80], (3, 382), 0, 0.36, (0, 0, 0), 1)
    tiles.append(crop)
while len(tiles) % 3: tiles.append(np.full_like(tiles[0], 255))
cv2.imwrite(OUT, np.vstack([np.hstack(tiles[i:i + 3]) for i in range(0, len(tiles), 3)]), [cv2.IMWRITE_JPEG_QUALITY, 88]); print(len(tiles), 'tiles')
