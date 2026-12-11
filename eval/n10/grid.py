"""N10 picture: per echo the confidence over distance (v25 against N10) and the scene at four fixed distances.
    python eval/n10/grid.py curves.json rows.json out.png     rows.json: [{"title", "sub", "frames": dir}], same order as the curves"""
import glob, io, json, sys
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from PIL import Image, ImageDraw, ImageFont
C, M, out = json.load(open(sys.argv[1])), json.load(open(sys.argv[2], encoding='utf-8')), sys.argv[3]; AT = (600, 450, 300, 150); A, B, INK, SUB = '#eb6834', '#2a78d6', '#0b0b0b', '#52514e'
F = lambda s, b='': ImageFont.truetype(f'C:/Windows/Fonts/segoeui{b}.ttf', s); W, PW, PH, CH = 1600, 385, 270, 300; RH = 92 + CH + PH + 84
head = M[0]; rows = M[1:]; im = Image.new('RGB', (W, 170 + len(C) * RH), 'white'); d = ImageDraw.Draw(im); d.text((20, 12), head['title'], fill=INK, font=F(42, 'b'))
for i, l in enumerate(head['sub']): d.text((20, 68 + i * 34), l, fill=SUB, font=F(25))
plt.rcParams.update({'font.family': 'Segoe UI', 'font.size': 18})
for k, (c, m) in enumerate(zip(C, rows)):
    y0 = 170 + k * RH; P = [p for p in c['pts'] if p[2] <= 720]; d.line((20, y0 - 6, W - 20, y0 - 6), fill='#e1e0d9', width=2); d.text((20, y0), m['title'], fill=INK, font=F(32, 'b')); d.text((20, y0 + 44), m['sub'], fill=SUB, font=F(24))
    f, ax = plt.subplots(figsize=(15.6, CH / 100), dpi=100); x = [p[2] for p in P]
    ax.axhspan(30, 103, color='#f0efec', lw=0); ax.plot(x, [100 * p[3] for p in P], color=A, lw=1.6, label='v25'); ax.plot(x, [100 * p[5] for p in P], color=B, lw=3, label='N10'); ax.set_xlim(720, 0); ax.set_ylim(0, 103); ax.set_yticks([0, 30, 60, 90]); ax.set_yticklabels(['0 %', '30 %', '60 %', '90 %'])
    ax.set_xticks([700, 600, 500, 400, 300, 200, 100]); ax.set_xticklabels([f'{t} m' for t in (700, 600, 500, 400, 300, 200, 100)]); ax.tick_params(colors=SUB, length=0); [ax.spines[s].set_visible(False) for s in ('top', 'right', 'left')]; ax.spines['bottom'].set_color('#c3c2b7'); ax.text(712, 92, 'alarm', color=SUB, va='center'); [ax.axvline(a, color='#c3c2b7', lw=1, ls=(0, (2, 3))) for a in AT]
    for n, (t, col) in enumerate((('v25', A), ('N10', B))): d.line((1330 + n * 130, y0 + 60, 1370 + n * 130, y0 + 60), fill=col, width=3 + 3 * n); d.text((1378 + n * 130, y0 + 42), t, fill=INK, font=F(25))
    f.subplots_adjust(.045, .13, .995, .99); bio = io.BytesIO(); f.savefig(bio, format='png'); plt.close(f); im.paste(Image.open(bio).convert('RGB'), (20, y0 + 84))
    fs = sorted(glob.glob(m['frames'] + '/*.jpg'))
    for j, a in enumerate(AT):
        p = min(c['pts'], key=lambda p: abs(p[2] - a)); xx, yy = 20 + j * (PW + 6), y0 + 88 + CH
        fr = next((g for g in fs if f'_{p[1]}' in g), None); d.text((xx, yy + PH + 4), f'{p[2]:.0f} m' if abs(p[2] - a) < 12 else 'no radar echo yet', fill=INK, font=F(26, 'b'))
        if fr is None or abs(p[2] - a) > 12 or p[7] is None: continue
        hp = 4655 * 1.7 / p[2]; h = max(26., 1.9 * hp); w = h * PW / PH; u, v = p[7], p[8] - .45 * hp; I = Image.open(fr).convert('RGB').resize((PW, PH), Image.BICUBIC, box=(u - w / 2, v - h / 2, u + w / 2, v + h / 2)); im.paste(I, (xx, yy)); q = PH / h; X, Y, S = xx + PW / 2, yy + PH / 2, q * hp
        for sx in (-1, 1):
            bx = X + sx * .42 * S; [d.line((bx, by, bx - sx * 14, by), fill='white', width=3) or d.line((bx, by, bx, by + sy * 14), fill='white', width=3) for by, sy in ((Y - .55 * S, 1), (Y + .45 * S, -1))]
        for n, (pc, cl, col) in enumerate(((p[3], p[4], A), (p[5], p[6], B))):
            t = f"{('v25', 'N10')[n]} {100 * pc:.0f} %" + (' alarm' if pc >= .3 else ''); bx = xx + (95 if n == 0 else 95); d.rectangle((xx + 92, yy + PH + 12 + n * 32, xx + 108, yy + PH + 28 + n * 32), fill=col); d.text((xx + 116, yy + PH + 3 + n * 32), t, fill=INK if pc >= .3 else SUB, font=F(25, 'b' if pc >= .3 else ''))
im.save(out, optimize=True); print(out, im.size)
