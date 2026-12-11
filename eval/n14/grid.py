"""N14 picture for the phone.   python eval/n14/grid.py <main folder> <extract dir> <out png>"""
import os, pickle, sys
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import variants as X
M, S, OUT = sys.argv[1:4]; FN = lambda s, b='': ImageFont.truetype(f'C:/Windows/Fonts/segoeui{b}.ttf', s); BL, OR, GR, INK, MU = '#2a78d6', '#eb6834', '#0a8f3c', '#1a1a1a', '#555555'
D = {s: pickle.load(open(f'{S}/fix/{s}.pkl', 'rb')) for s in ('scenA', 'scenB', 'scenE', 'scenF', 'scenJ')}; D['ride'] = pickle.load(open(f'{S}/ride.pkl', 'rb'))


ALL = {}


def rows(s):
    X.F = 10994. if s == 'ride' else 10572.; out = []
    for nm in ('median', 'final'):
        d, L = {}, []
        for i, c, t, z, e in X.replay(D[s], X.V[nm]):
            if t: d[(i, t)] = (z, e); L.append((z, e))
        out.append(d); ALL[(s, nm)] = L
    return out


R = {s: rows(s) for s in D}; im = Image.new('RGB', (1600, 1690), 'white'); d = ImageDraw.Draw(im)
d.text((20, 10), 'N14: how far is a person that only the camera sees?', fill=INK, font=FN(42, 'b'))
x = 20
for c, t in ((GR, 'true place'), (OR, 'v25 (middle of the last 15)'), (BL, 'N14 (one place fitted to all views so far)')): d.rectangle((x, 84, x + 46, 94), fill=c); d.text((x + 56, 70), t, fill=INK, font=FN(28)); x += 100 + int(d.textlength(t, font=FN(28)))
tiles = [('scenB', 'P3', 250, 'Scene B'), ('scenA', 'P1', 230, 'Scene A (check)'), ('scenE', 'E_person', 140, 'Scene E (check)'), ('scenJ', 'J_child', 60, 'Scene J, child (check)'),
         ('scenF', 'R1_person_a', 150, 'Scene F'), ('ride', 'person_near', 250, 'Real ride'), ('ride', 'person_near', 150, 'Real ride'), ('ride', 'person_near', 90, 'Real ride')]
W, H = 384, 400
for n, (s, t, z0, name) in enumerate(tiles):
    F = 10994. if s == 'ride' else 10572.; a, b = R[s]; k = min((k for k in a if k in b and k[1] == t), key=lambda k: abs(a[k][0] - z0)); r = next(r for r in D[s] if r['index'] == k[0]); z = a[k][0]; img = cv2.imread(r['file'])
    if s == 'ride':
        q = [c for c in r['blobs'] if c['h'] * z / 4655 < 2.2]; c = max(q, key=lambda c: c['u']); u, v, hp = c['u'], c['v'], 4655 * 1.75 / z
    else: u, v, hp = r['true'][t]['u'], r['true'][t]['v'], r['true'][t]['hp']
    ch = hp * 1.7; kz = H / ch; cy = v - hp * .38; T = np.float32([[kz, 0, W / 2 - u * kz], [0, kz, H / 2 - cy * kz]]); g = Image.fromarray(cv2.warpAffine(img, T, (W, H), flags=cv2.INTER_CUBIC)[:, :, ::-1]); e = ImageDraw.Draw(g)
    for e_, c, x0, x1 in ((z, GR, 0, 120), (a[k][1], OR, 135, 250), (b[k][1], BL, 265, W)):
        y = min(H - 5, max(4, H / 2 + (v + F / e_ - F / z - cy) * kz)); e.rectangle((x0, y - 4, x1, y + 4), fill=c, outline='white')
    x, y = 12 + (n % 4) * (W + 12), 122 + (n // 4) * (H + 92); im.paste(g, (x, y)); d.text((x, y + H + 2), name, fill=INK, font=FN(28, 'b')); d.text((x, y + H + 38), f'true {z:.0f} m', fill=INK, font=FN(25))
    for xx, c, v_ in ((x + 138, OR, a[k][1]), (x + 258, BL, b[k][1])):
        off = abs(v_ - z) > max(5, .03 * z); d.rectangle((xx, y + H + 48, xx + 16, y + H + 64), fill=c); d.text((xx + 22, y + H + 38), f'{v_:.0f}' + (' off' if off else ''), fill='#b3261e' if off else INK, font=FN(25, 'b' if off else ''))
Y0, Y1, TOP = 1260, 1560, 1118
for p, (ss, ttl) in enumerate(((('scenA', 'scenE', 'scenJ'), 'Pasted persons, check scenes A, E, J'), (('ride',), 'Real persons, ride without radar'))):
    x0, x1 = 90 + p * 790, 770 + p * 790; fx = lambda z: x0 + (z - 20) / 300 * (x1 - x0); fy = lambda e: (Y0 + Y1) / 2 - np.clip(e, -30, 30) / 60 * (Y1 - Y0)
    q = [[v for s in ss for v in ALL[(s, m)]] for m in ('median', 'final')]; pc = [100 * np.mean([abs(e - z) > max(5, .03 * z) for z, e in w]) for w in q]
    d.text((x0 - 60, TOP), ttl, fill=INK, font=FN(30, 'b')); xx = x0 - 60; d.text((xx, TOP + 42), 'Outside allowed:', fill=INK, font=FN(27)); xx += 220
    for c, nm, v in ((OR, 'v25', pc[0]), (BL, 'N14', pc[1])): d.rectangle((xx, TOP + 54, xx + 18, TOP + 72), fill=c); d.text((xx + 26, TOP + 42), f'{nm} {v:.0f} %', fill=INK, font=FN(27, 'b')); xx += 160
    zz = np.arange(20, 321, 5); d.polygon([(fx(z), fy(max(5, .03 * z))) for z in zz] + [(fx(z), fy(-max(5, .03 * z))) for z in zz[::-1]], fill='#e9ece9'); d.text((x1 - 8, (Y0 + Y1) / 2 - 30), 'allowed', fill=MU, font=FN(22), anchor='ra')
    for e in (-20, 0, 20): d.line((x0, fy(e), x1, fy(e)), fill='#cfcfcf', width=1); d.text((x0 - 8, fy(e)), f'{e:+d}' if e else '0', fill=MU, font=FN(23), anchor='rm')
    for z in (50, 100, 150, 200, 250, 300): d.text((fx(z), Y1 + 6), f'{z}', fill=MU, font=FN(23), anchor='ma')
    d.text((x1, Y1 + 36), 'true distance (m)', fill=MU, font=FN(23), anchor='ra'); d.text((x0 - 60, Y0 - 34), 'typical error (m), + = reported too far', fill=MU, font=FN(23))
    for m, c in ((0, OR), (1, BL)):
        P = []
        for lo in range(20, 320, 30):
            w = [e - z for z, e in q[m] if lo <= z < lo + 30]
            if len(w) >= 5: P.append((fx(lo + 15), fy(np.median(w))))
        d.line(P, fill=c, width=5, joint='curve'); [d.ellipse((a - 7, b - 7, a + 7, b + 7), fill=c, outline='white', width=2) for a, b in P]
d.text((20, 1640), 'Pasted persons: distances corrected for a 4 % placing fault in the scenes. The ride chose nothing.', fill=MU, font=FN(25))
im.save(OUT, optimize=True); print(os.path.getsize(OUT))
