"""N27 picture, step 2.   python eval/n27/grid.py <cases.json> <folder with the frames> <out.png>
Left: zoomed picture with the body (blue box), the place the camera remembers for it (blue line) and the radar echoes (yellow / orange lines at the row where their foot would be).
Right: the same on a distance scale, with the confidence of each echo before and after."""
import json, os, sys
from PIL import Image, ImageDraw, ImageFont
C = json.load(open(sys.argv[1], encoding='utf-8')); D, out = sys.argv[2:4]; font = lambda n, b=True: ImageFont.truetype('C:/Windows/Fonts/%s.ttf' % ('segoeuib' if b else 'segoeui'), n)
W, IW, IH, PAD = 1600, 620, 400, 16; RED, GRN, GREY, INK, BLUE, ORG = (200, 30, 40), (20, 125, 60), (95, 95, 95), (25, 25, 25), (30, 120, 220), (225, 120, 0); H0 = 150; RH = IH + 106
S = Image.new('RGB', (W, H0 + len(C) * RH), 'white'); d = ImageDraw.Draw(S)
d.text((PAD, 6), 'The camera remembers where each body stands', font=font(42), fill=INK); d.text((PAD, 62), 'Blue box: body. Blue line / bar: the place the camera remembers for it. Orange: radar echoes (the line shows where their feet would be).', font=font(24, False), fill=GREY)
d.text((PAD, 96), 'Numbers: confidence of the echo before (v25 + N9) and after (N27). From 30 % on it is an alarm.', font=font(24, False), fill=GREY)
for i, c in enumerate(C):
    y = H0 + i * RH; b = c['body']; x = b['box']; d.line([0, y - 6, W, y - 6], fill=(215, 215, 215), width=2); d.text((PAD, y), c['title'], font=font(30), fill=INK); d.text((PAD, y + 42), c['verdict'], font=font(25, False), fill={'good': GRN, 'bad': RED}.get(c['kind'], GREY)); y += 84
    ech = [e for e in c['echoes'] if e[0] in c['show']]; rw = lambda Z: c['hor'] + 10610 / Z; rows = [rw(e[1]) for e in ech if abs(rw(e[1]) - x['v']) < 1.6 * max(x['h'], 18)] + [x['v'], x['v'] - x['h']]; h = max(2.0 * x['h'], 1.35 * (max(rows) - min(rows)), 46); k = IH / h; w = IW / k; y0 = (max(rows) + min(rows)) / 2 - h / 2; x0 = x['u'] - w / 2
    t = Image.open(os.path.join(D, c['scene'] + '_' + os.path.basename(c['file']))).convert('RGB').resize((IW, IH), Image.LANCZOS, (max(0, x0), max(0, y0), min(1280, x0 + w), min(720, y0 + h))); q = ImageDraw.Draw(t); X, Y = (lambda u: (u - x0) * k), (lambda v: (v - y0) * k)
    q.rectangle([X(x['u'] - x['w'] / 2) - 4, Y(x['v'] - x['h']) - 4, X(x['u'] + x['w'] / 2) + 4, Y(x['v']) + 4], outline=(60, 170, 255), width=5); yb = Y(rw(b['Z'])); q.line([0, yb, 150, yb], fill=(60, 170, 255), width=7); q.line([IW - 150, yb, IW, yb], fill=(60, 170, 255), width=7)
    for e in ech:
        ye = Y(rw(e[1]))
        if 4 < ye < IH - 4:
            for a in range(0, IW, 30): q.line([a, ye, a + 15, ye], fill=(255, 175, 0), width=4)
    S.paste(t, (PAD, y)); L, R = IW + 3 * PAD + 10, W - 50; Zs = [e[1] for e in ech] + [b['Z'] - b['sd'], b['Z'] + b['sd'], b['true']]; lo, hi = max(0, min(Zs) - 40), max(Zs) + 40; G = lambda z: L + (z - lo) / (hi - lo) * (R - L); yy = y + 215
    d.rectangle([G(b['Z'] - b['sd']), yy - 22, G(b['Z'] + b['sd']), yy + 22], fill=(200, 225, 250)); d.line([L, yy, R, yy], fill=INK, width=3); d.line([G(b['Z']), yy - 30, G(b['Z']), yy + 30], fill=BLUE, width=8)
    s = f"camera: {b['Z']:.0f} m (± {b['sd']:.0f})"; tw = d.textlength(s, font=font(26)); tx = min(max(L, G(b['Z']) - tw / 2), R - tw + 30); d.text((tx, yy + 34), s, font=font(26), fill=BLUE); s = f"body really at {b['true']:.0f} m" + (' (roughly)' if c['scene'] == 'ride' else ''); tw = d.textlength(s, font=font(24, False)); d.text((min(max(L, G(b['true']) - tw / 2), R - tw + 30), yy + 68), s, font=font(24, False), fill=GREY); d.line([G(b['true']), yy + 2, G(b['true']), yy + 22], fill=INK, width=4)
    used, txt = [], []
    for j, e in enumerate(sorted(ech, key=lambda e: -e[1])):
        gx = G(e[1]); d.ellipse([gx - 10, yy - 10, gx + 10, yy + 10], fill=ORG); nm = f"{c['show'][e[0]]}, {e[1]:.0f} m"; p1, p2 = '%d %%' % round(100 * e[2]), '%d %%' % round(100 * e[3]); f1, f2 = font(25), font(30); ww = max(d.textlength(nm, font=f1), d.textlength(p1 + ' → ' + p2, font=f2)); lv = 0; bx = min(max(L - 10, gx - ww / 2), R + 40 - ww)
        while any(lv == l and bx < u1 + 20 and bx + ww > u0 - 20 for l, u0, u1 in used): lv += 1
        used.append((lv, bx, bx + ww)); ty = yy - 112 - 88 * lv; d.line([gx, ty + 72, gx, yy - 10], fill=ORG, width=3); txt.append((bx, ty, ww, nm, f1, f2, p1, p2, e))
    for bx, ty, ww, nm, f1, f2, p1, p2, e in txt:
        d.rectangle([bx - 4, ty, bx + ww + 4, ty + 72], fill='white'); d.text((bx, ty), nm, font=f1, fill=INK); true = e[0] in c.get('real', []); a = bx
        for s, p in ((p1, e[2]), (' → ', None), (p2, e[3])): d.text((a, ty + 32), s, font=f2, fill=INK if p is None else (GRN if (p >= .3) == true else RED)); a += d.textlength(s, font=f2)
    d.text((L - 10, y + IH - 42), 'green = right (alarm on a real object, none on an empty place), red = wrong', font=font(22, False), fill=GREY)
S.save(out, optimize=True); print(S.size, os.path.getsize(out) // 1024, 'KB')
