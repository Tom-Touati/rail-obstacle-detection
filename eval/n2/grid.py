"""Image grid: python grid.py n2_set.pkl n2_extra.pkl all_meta.pkl feats_all final_p.npz out.png. CHECK only, real crops only. Per class and size: left = the crop whose probability of the true answer is the median
of its cell, right = the wrong answer given with the highest confidence (a different physical object than in the other columns of the row where possible; empty if there is none)."""
import pickle, sys
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont
import score as S
sa, sb, meta, fd, pf, out = sys.argv[1:7]; D = S.Data(meta, fd); PX = [s['patches'][0] for f in (sa, sb) for s in pickle.load(open(f, 'rb'))]; p = np.load(pf)['p']; ck = (D.split == 'check') & D.now & D.up & ~D.pasted
NM = ['person', 'pole', 'object', 'vehicle', 'nothing']; ROWS = ['Person', 'Pole, post,\nsignal', 'Low object:\nbox, weight,\ncabinet', 'Vehicle', 'Nothing\n(clear place)']; t, g, lab, gap = 136, 4, 118, 14
F = lambda s, b=False: ImageFont.truetype('arialbd.ttf' if b else 'arial.ttf', s); W = lab + 5 * (2 * (t + g) + gap); HH = 128; RH = t + 46; im = Image.new('RGB', (W, HH + 5 * RH + 60), 'white'); d = ImageDraw.Draw(im)
d.text((10, 8), 'What is it? Answers on recordings never used for training', font=F(30, True), fill='black'); d.text((10, 46), 'Left of each pair: the median case. Right: the most confident wrong answer (red), if there is one. Text: our answer and how sure. Tiles are 3 person heights wide, enlarged.', font=F(19), fill=(70, 70, 70))
for j, s in enumerate(S.SIZES):
    x = lab + j * (2 * (t + g) + gap); d.rectangle([x, 76, x + 2 * t + g, 120], fill=(235, 239, 245)); d.text((x + 8, 78), f'{s} px person height', font=F(21, True), fill='black'); d.text((x + 8, 101), f'about {4655 * 1.7 / s:.0f} m away', font=F(16), fill=(70, 70, 70))


def tile(k, x, y):
    s = D.S[D.i[k]]; hp = s['size']; h = 1.5 * hp; a = t / (2 * h); z = cv2.warpAffine(PX[D.i[k]], np.float64([[a, 0, -(80 - h) * a], [0, a, -(110 - 2 * hp) * a]]), (t, t), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT_101)
    c = z.astype(np.float32); lo, hi = np.percentile(c, [1, 99]); c = np.clip((c - lo) / max(hi - lo, 40) * 235 + 10, 0, 255).astype(np.uint8); q = p[k]; a = int(q.argmax()); ok = a == D.y[k]; col = (22, 130, 60) if ok else (200, 30, 30)
    im.paste(Image.fromarray(c[:, :, ::-1]), (x, y)); d.rectangle([x - 2, y - 2, x + t + 1, y + t + 1], outline=col, width=3); d.text((x, y + t + 4), NM[a], font=F(18, True), fill=col); d.text((x, y + t + 22), f'{100 * q[a]:.0f} % sure', font=F(16), fill=col)


for r in range(5):
    y = HH + r * RH; d.multiline_text((6, y + 30), ROWS[r], font=F(18, True), fill='black', spacing=3); used = set()
    for j, s in enumerate(S.SIZES):
        m = np.where(ck & (D.y == r) & (D.size == s))[0]; x = lab + j * (2 * (t + g) + gap) + 2
        if not len(m):
            continue
        q = p[m, r]; tile(m[np.argsort(q)[len(q) // 2]], x, y); w = m[p[m].argmax(1) != r]; w = w[np.argsort(-p[w].max(1))]; w = [k for k in w if D.obj[k] not in used] or list(w)
        if len(w):
            used.add(D.obj[w[0]]); tile(w[0], x + t + g, y); n = len(m)
d.text((10, HH + 5 * RH + 4), 'Images: RailGoerl24 and OSDaR23, shrunk to the far size with blur, noise and JPEG; mirrored edges where the photo ended. Brightness of the tiles is stretched for viewing only.', font=F(17), fill=(70, 70, 70))
im = im.quantize(256, dither=Image.NONE) if len(sys.argv) > 7 else im; im.save(out, optimize=True); print(im.size)
