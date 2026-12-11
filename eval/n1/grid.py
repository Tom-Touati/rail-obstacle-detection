"""N1 + N9 picture: one row per case, before | after.   python eval/n1/grid.py <cases.json> <out.png>
cases: list of dict(title, image, echo=[label, row, column, metres], bodies=[[label, u, foot, h]], before=[text, alarm?], after=[text, alarm?], verdict)"""
import json, sys
from PIL import Image, ImageDraw, ImageFont
W, PAD, TH = 1600, 14, 330
font = lambda n, b=True: ImageFont.truetype('C:/Windows/Fonts/%s.ttf' % ('segoeuib' if b else 'segoeui'), n)
RED, GRN, GREY, INK = (200, 30, 40), (20, 125, 60), (95, 95, 95), (25, 25, 25)
C = json.load(open(sys.argv[1], encoding='utf-8')); rows = []


def tile(c, w, txt):
    im = Image.open(c['image']).convert('RGB'); u, v0, hp = c['echo'][2], c['echo'][1], c['view']
    k = TH / hp; sw = w / k; x0 = max(0, min(1280 - sw, u - sw / 2)); y0 = max(0, min(720 - hp, c['top'])); t = im.resize((w, TH), Image.LANCZOS, (x0, y0, x0 + sw, y0 + hp)); d = ImageDraw.Draw(t)
    X, Y = (lambda x: (x - x0) * k), (lambda y: (y - y0) * k)
    for n, (lab, bu, bv, bh, bw) in enumerate(c['bodies']):
        d.rectangle([X(bu - bw / 2) - 3, Y(bv - bh) - 3, X(bu + bw / 2) + 3, Y(bv + 1) + 3], outline=(60, 170, 255), width=4)
        left = n and bu < c['bodies'][0][1] and abs(bv - c['bodies'][0][2]) < 15; f = font(24)
        d.text((X(bu - bw / 2) - 12 - d.textlength(lab, font=f) if left else X(bu + bw / 2) + 10, Y(bv - bh) + (40 if left else -6)), lab, font=font(24), fill=(255, 255, 255), stroke_width=3, stroke_fill=(0, 60, 120))
    y = Y(v0)
    for x in range(0, w, 26): d.line([x, y, x + 14, y], fill=(255, 190, 0), width=4)
    d.text((10, min(TH - 36, y + 4)), c['echo'][0], font=font(24), fill=(255, 200, 40), stroke_width=3, stroke_fill=(0, 0, 0))
    col = RED if txt[1] else GRN; f = font(26); bw = d.textlength(txt[0], font=f); d.rectangle([0, 0, bw + 24, 42], fill=col); d.text((12, 3), txt[0], font=f, fill=(255, 255, 255))
    return t


H0 = 176; w = (W - 3 * PAD) // 2; H = H0 + len(C) * (TH + 84) + 20; S = Image.new('RGB', (W, H), 'white'); d = ImageDraw.Draw(S)
head = json.load(open(sys.argv[1].replace('.json', '_head.json'), encoding='utf-8'))
d.text((PAD, 6), head[0], font=font(38), fill=INK); d.text((PAD, 56), head[1], font=font(24, False), fill=GREY); d.text((PAD, 84), head[2], font=font(24, False), fill=GREY); d.text((PAD, 126), 'Before (v25)', font=font(30), fill=INK); d.text((2 * PAD + w, 126), 'After (N1 + N9)', font=font(30), fill=INK)
y = H0
for c in C:
    d.text((PAD, y), c['title'], font=font(27), fill=INK); d.text((PAD, y + 35), c['verdict'], font=font(24, False), fill=RED if c.get('bad') else GRN if c.get('good') else GREY); y += 70
    S.paste(tile(c, w, c['before']), (PAD, y)); S.paste(tile(c, w, c['after']), (2 * PAD + w, y)); y += TH + 14
S.save(sys.argv[2], optimize=True); print(S.size)
