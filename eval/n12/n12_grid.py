"""N12 image grid. Rows chosen by rule from CHECK: at about 300, 450, 600, 750 m the person window whose single-crop score is the median of those within 12 % of the distance; a real pole of the N2 set (person height 14 px, about 565 m);
the clear place with the strongest false person in any method; the ride's nearer person closest to 700 m (a look, report only).
    python eval/n12/n12_grid.py pick far_set.pkl n2_set.pkl far_scores.json sil_prefix_far.json grid_set.pkl      then n12_maps.py grid_set.pkl DIR --images ... and sil_maps.py far grid_set.pkl DIR/sil.npz
    python eval/n12/n12_grid.py draw grid_set.pkl DIR out.png"""
import json, os, pickle, sys
import numpy as np
import cv2
COLS = [('one', 'One frame x4 (v25)'), ('wie5', 'Burst merge, 5 fr.'), ('vsrc5', 'SR net, 1 frame'), ('vsr5', 'SR net, 5 frames'), ('gan', 'GAN, 1 frame'), ('sil', 'Mean silhouette, 5')]
HK = 4655.0 * 1.7


def pick(far, n2, scores, sil, out):
    W = pickle.load(open(far, 'rb')); R = {k: np.array(v) for k, v in json.load(open(scores)).items()}; Q = {k: np.array(v) for k, v in json.load(open(sil)).items()}; sp, kd = [np.array([w[k] for w in W]) for k in ('split', 'kind')]; Z = np.array([w['Z'] for w in W]); ck = (sp == 'check') & (kd == 'clear')
    ms = ('one', 'wie5', 'vsrc5', 'vsr5', 'gan'); T = {m: float(np.quantile(R[m][ck], .95, method='higher')) for m in ms}; T['sil'] = float(np.quantile(Q['sil5c'][ck], .95, method='higher')); G = []

    def add(i, title):
        G.append(dict(W[i], title=title, score={**{m: float(R[m][i]) for m in ms}, 'sil': float(Q['sil5c'][i])}))
    for z in (300, 450, 600, 750):
        c = np.where((sp == 'check') & (kd == 'person') & (np.abs(Z / z - 1) < .12))[0]; i = c[np.argsort(R['one'][c])[len(c) // 2]]; add(i, f"{'Real person' if W[i]['src'] == 'osdar' else 'Pasted person'}, {Z[i]:.0f} m")
    S = pickle.load(open(n2, 'rb')); c = [s for s in S if s['split'] == 'check' and s['cls'] == 'pole' and ('catenary' in s['obj'] or 'signal_pole' in s['obj']) and s['size'] == 14 and len(s['patches']) == 5]; s = c[len(c) // 2]; M = np.array([[1, 0, 48 - 80], [0, 1, 70 - 110], [0, 0, 1]], float)
    G.append(dict(frames=s['patches'], M=dict(klt=[M] * 5), Z=HK / 14, kind='pole', split='check', src=s['src'], name=s['obj'], title='Real pole, 565 m', score={}))
    c = np.where(ck)[0]; i = c[np.argmax(np.max([R[m][c] / T[m] for m in ms], 0))]; add(i, f'Clear place, {Z[i]:.0f} m'); c = np.where(kd == 'person_near')[0]; i = c[np.argmin(np.abs(Z[c] - 700))]; add(i, f'Ride, nearer person, {Z[i]:.0f} m')
    pickle.dump(dict(G=G, T=T), open(out + '.meta', 'wb')); pickle.dump(G, open(out, 'wb')); print([(g['title'], g['name'], {k: round(v, 3) for k, v in g['score'].items()}) for g in G], T)


def draw(setf, D, out):
    if not hasattr(np, '_core'):                                              # pickles of numpy 2 read by numpy 1
        import numpy.core as c, numpy.core.multiarray as m1, numpy.core.numeric as n1; sys.modules.update({'numpy._core': c, 'numpy._core.multiarray': m1, 'numpy._core.numeric': n1})
    X = pickle.load(open(setf + '.meta', 'rb')); G, T = X['G'], X['T']; I = {m: np.load(os.path.join(D, f'img_{m}.npy')) for m, _ in COLS[:-1]}; s = np.load(os.path.join(D, 'sil.npz')); J, P = s['J'], s['maps'].astype(np.float32); TW, TH, CAP = 258, 200, 46; F = cv2.FONT_HERSHEY_SIMPLEX
    from PIL import Image, ImageDraw, ImageFont
    font = lambda z, b=False: ImageFont.truetype('C:/Windows/Fonts/segoeui' + ('b' if b else '') + '.ttf', z); rows = len(G); HD = 92; img = Image.new('RGB', (20 + len(COLS) * (TW + 4), HD + rows * (TH + CAP + 34) + 40), 'white'); d = ImageDraw.Draw(img)
    d.text((14, 6), X.get('headline', 'One enlarged frame is as good as five merged frames'), font=font(30, True), fill='black')
    for k, (_, n) in enumerate(COLS):
        d.text((14 + k * (TW + 4), 54), n, font=font(22, True), fill=(40, 40, 40))
    for r, g in enumerate(G):
        y = HD + r * (TH + CAP + 34); hp = HK / g['Z']; h = max(26.0, 1.7 * hp); wd = h * TW / TH; tr = np.array(g.get('true', [48., 70.]), float); cy = tr[1] - .45 * hp; d.text((14, y), g['title'] + f', {hp:.0f} px tall' * (g['kind'] not in ('clear', 'pole')), font=font(22, True), fill='black')
        for k, (m, _) in enumerate(COLS):
            z = TH / (h * 4); A = np.array([[z, 0, TW / 2 - z * 4 * (tr[0] + .5)], [0, z, TH / 2 - z * 4 * (cy + .5)]])
            if m == 'sil':
                q = np.where(J[:, 0] == r)[0][:5]; a = P[q].mean(0); f = a.sum(0); pk = max(float(f[int(max(0, 70 - hp)):74, int(48 - .5 * hp):int(49 + .5 * hp)].max()), .02); v = np.clip(f / pk, 0, 1); sh = a[0] / np.maximum(f, 1e-6); c = np.stack([60 + 195 * v * 1, 60 + 195 * v * (1 - .45 * sh), 60 + 195 * v * (1 - sh)], -1); t = cv2.warpAffine(cv2.resize(c.astype(np.float32), (384, 384), interpolation=cv2.INTER_CUBIC), A, (TW, TH)).clip(0, 255).astype(np.uint8)
            else:
                t = cv2.warpAffine(I[m][r], A, (TW, TH), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)[:, :, ::-1]
            x = 14 + k * (TW + 4); img.paste(Image.fromarray(t), (x, y + 32)); sc = g['score'].get(m)
            if sc is None:
                continue
            hit = sc > T[m]; clear = g['kind'] == 'clear'; txt = ('FALSE ALARM' if hit else 'quiet') if clear else ('person found' if hit else 'missed'); d.text((x, y + 34 + TH), txt, font=font(22, hit), fill=(190, 30, 30) if hit == clear else (20, 120, 40))
    d.text((14, img.height - 38), 'Found = above the level that 5 % of clear places reach. Silhouette: orange = network says person, white = other things. SR = super-resolution.', font=font(20), fill=(70, 70, 70)); img.save(out); n = 256
    while os.path.getsize(out) > 1.9e6 and n > 30:
        img.quantize(n, dither=Image.Dither.NONE).save(out, optimize=True); n //= 2
    print(img.size, os.path.getsize(out))


if __name__ == '__main__':
    {'pick': pick, 'draw': draw}[sys.argv[1]](*sys.argv[2:])
