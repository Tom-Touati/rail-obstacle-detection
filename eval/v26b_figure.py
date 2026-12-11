"""The part B picture: camera | expected rail, seen and missing | one colour per object, size in metres | confidence split.
    python eval/v26b_figure.py OUT.png RGIMGDIR [--conf json]    (conf: {"row key": [[radar, blob, identity, probability], ...]} from the wired system)"""
import sys
from v26b_drawrg import *
from PIL import Image, ImageDraw, ImageFont

FB, FN = ['/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf']
W = 400
THR = B.SCORE_MIN
PAL = [(255, 60, 200), (255, 170, 0), (0, 190, 255), (170, 110, 255)]
font = lambda s, b=False: ImageFont.truetype(FB if b else FN, s)


def tiles(img, ax, bl, rail, crop):
    x0, y0, w = crop; h = int(w * .62); rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    xs = np.arange(ax.W)[None, :]; full = 0.5 * P.RAIL_BAND_W * P.F_PX / ax.Z[:, None]; half = np.maximum(ax.half, 0)[:, None] * P.F_PX / ax.Z[:, None]
    band = (np.abs(xs - ax.u[:, None]) <= full) & (ax.Z[:, None] < 200) & ((P.RAIL_BAND_W * P.F_PX / ax.Z)[:, None] > 8); jud = band & ax.judged[:, None] & (np.abs(xs - ax.u[:, None]) <= half)
    seen = rail >= int(255 * B.SEEN_P); g = (rgb * .6).astype(np.float32)
    mix = lambda t, m, c, a: t.__setitem__(m, (1 - a) * t[m] + a * np.array(c, np.float32))
    t2 = g.copy(); mix(t2, band & ~jud, (150, 150, 150), .45); mix(t2, jud & seen, (40, 210, 60), .55); mix(t2, jud & ~seen, (255, 40, 40), .75)
    t3 = g.copy(); mix(t3, jud & seen, (40, 210, 60), .25); n = 0; lst = []
    for b in sorted((b for b in bl if b['kind'] == 'blob' and b['score'] >= THR), key=lambda b: b['z_foot']):
        col = PAL[n % 4]; n += 1; pts = []
        for r, (i, j) in b['reg'].items():
            k = P.F_PX / ax.Z[r]; a, e = int(max(0, ax.u[r] + (B.LAT[i] - .025) * k)), int(ax.u[r] + (B.LAT[j] + .025) * k) + 1
            t3[r, a:e] = .2 * t3[r, a:e] + .8 * np.array(col, np.float32); pts += [(a, r), (e, r)]
        lst.append((col, b, pts))
    out = []
    for t in (rgb, t2, t3):
        c = np.clip(t, 0, 255).astype(np.uint8)[max(0, y0):y0 + h, max(0, x0):x0 + w]; out.append(Image.fromarray(cv2.resize(c, (W - 6, int((W - 6) * .62)), interpolation=cv2.INTER_AREA)))
    return out, lst


def text(d, xy, lines, size=15, fill=(20, 20, 20), bold=False):
    x, y = xy
    for s in lines:
        f = font(size, bold); words, cur = s.split(' '), ''
        for w_ in words:
            if d.textlength((cur + ' ' + w_).strip(), font=f) > W - 14:
                d.text((x, y), cur, font=f, fill=fill); y += size + 4; cur = w_
            else:
                cur = (cur + ' ' + w_).strip()
        d.text((x, y), cur, font=f, fill=fill); y += size + 5
    return y


def what(b):
    s = f"{b['z_foot']:.0f} m ahead" if not b['foot_cut'] else 'right in front (foot below the picture)'
    h = f"at least {b['h_m']:.1f} m high" if (b['open_top'] or b['h_m'] > 1.2) else f"{b['h_m']:.1f} m high"
    return f"{s}: {b['w_m']:.1f} m wide on the track, {h}"


ROWS = [('ride:680', 'Ride 680: two persons', (500, 300, 320)), ('ride:715', 'Ride 715: two persons, switch blades', (420, 330, 460)), ('ride:737', 'Ride 737: one near, one far', (380, 300, 560)),
        ('ride:760', 'Ride 760: two persons, curve starts', (380, 300, 560)), ('scenH:360', 'Beam across the rails, 94 m (pasted)', (500, 350, 330)), ('scenI:260', 'CHECK scene: box, 142 m (pasted)', (560, 370, 220)),
        ('scenH:449', 'Branch on the rails, 63 m (pasted): MISSED', (430, 350, 460)), ('rg:14_00000780', 'CHECK: real ladder across the track (today: no)', (330, 170, 620)), ('rg:48_00000420', 'CHECK: real person lying across (today: no)', (430, 130, 520)),
        ('rg:11_00001980', 'Real switch, clear: nothing reported', (330, 170, 620)), ('ride:775', 'Ride 775: curve', (380, 300, 560)),
        ('rg:54_00001920', 'FALSE blob: very tight yard curve', (500, 100, 280)), ('rg:54_00000180', 'FALSE blob: same yard, far end', (500, 100, 280)), ('rg:54_00004350', 'CHECK, FALSE blob: line follows the wrong rails at a switch', (480, 100, 320))]


def main():
    conf = json.load(open(sys.argv[sys.argv.index('--conf') + 1], encoding='utf-8')) if '--conf' in sys.argv else {}
    heads = ['Camera', 'Expected rail: green = seen, red = missing, grey = too unsure to judge', 'One colour per object, size in metres', 'Confidence, split' if conf else 'Found by today\'s system (v25) / by the new blob']
    rows = []
    for key, title, crop in ROWS:
        p, i = key.split(':')
        if p == 'rg':
            an, k = geom(i); rail, lab = gray(f'{RGS}/rail/{i}.png'), gray(f'{RGS}/labels/{i}.png'); ax, bl, info = single(rail, lab, an, k); img = cv2.resize(cv2.imread(f'{sys.argv[2]}/{i}.jpg'), (1280, 720)); vh = P.V_H
        else:
            set_geom(); pk = Package(PK + ('/ride' if p == 'ride' else '/synth/' + p)); r = list(pk.run(int(i), int(i)))[-1]; ax, bl, rail, lab, vh = r['ax'], r['blobs'], r['rail'], r['labels'], r['v_h']; img = pk.image(int(i))
        from v26b_run import v25_blobs
        ts, lst = tiles(img, ax, bl, rail, crop); v25 = v25_blobs(lab, rail, vh); h = ts[0].height
        im = Image.new('RGB', (4 * W, h + 78), (255, 255, 255)); d = ImageDraw.Draw(im); d.text((6, 4), title, font=font(19, True), fill=(180, 20, 20) if ('FALSE' in title or 'MISSED' in title) else (10, 10, 10))
        for c, t in enumerate(ts):
            im.paste(t, (c * W + 3, 30))
        y = h + 32
        for n, (col, b, _) in enumerate(lst[:2]):
            d.rectangle((6 + 2 * W, y + 4, 18 + 2 * W, y + 16), fill=col); f = font(16); s = what(b)
            while d.textlength(s, font=f) > 2 * W - 40: s = s[:-2]
            d.text((24 + 2 * W, y), s, font=f, fill=(20, 20, 20)); y += 23
        if not lst:
            d.text((6 + 2 * W, y), 'no missing rail reported', font=font(15), fill=(60, 60, 60))
        y = 36; x = 3 * W + 8
        if conf:
            for n, (nm, ra, bo, idt, pr) in enumerate(conf.get(key, [])[:2]):
                d.text((x, y), f'{nm}: {100 * pr:.0f} %', font=font(17, True), fill=(10, 10, 10)); y += 24
                for lab_, v, col in (('radar', ra, (60, 90, 200)), ('blob', bo, (220, 60, 170)), ('identity', idt, (230, 140, 0))):
                    d.text((x, y), lab_, font=font(16), fill=(40, 40, 40)); L = int(min(abs(v), 5) * 46); d.rectangle((x + 70, y + 3, x + 70 + max(2, L), y + 14), fill=col if v >= 0 else (150, 150, 150)); d.text((x + 76 + L, y), f'{v:+.1f}', font=font(14), fill=(40, 40, 40)); y += 22
                y += 12
            if not conf.get(key):
                text(d, (x, y), ['nothing reported here' if p != 'rg' else 'single outside picture: no radar, no history'], 15)
        else:
            near = lambda b: any(abs(c['r1'] - b['r1']) < 9 + .06 * (b['r1'] - vh) and c['x0'] < ax.u[b['r1']] + (b['lat1'] + .2) * P.F_PX / ax.Z[b['r1']] and c['x1'] > ax.u[b['r1']] + (b['lat0'] - .2) * P.F_PX / ax.Z[b['r1']] for c in v25)
            if not lst:
                y = text(d, (x, y), ['new blob: nothing'], 16, bold=True)
            for n, (col, b, _) in enumerate(lst[:2]):
                d.rectangle((x, y + 3, x + 14, y + 17), fill=col); d.text((x + 20, y), f"v25 {'yes' if near(b) else 'no'}  /  new yes", font=font(16, True), fill=(10, 10, 10)); y += 24
                d.text((x + 20, y), f"clearness {b['depth']:.2f}, size score {b['score']:.2f}", font=font(14), fill=(40, 40, 40)); y += 19
                d.text((x + 20, y), f"seen in {b.get('hits', 1)} of the last 10 frames" if p != 'rg' else 'single picture', font=font(14), fill=(40, 40, 40)); y += 27
        rows.append(np.asarray(im))
    top = Image.new('RGB', (4 * W, 92), (25, 25, 35)); d = ImageDraw.Draw(top); d.text((8, 6), 'v26: what hides our rail is an object' + ('   (CHECK not passed: too many false blobs on outside pictures)' if conf else '  (DEV picture, confidence terms follow)'), font=font(24, True), fill=(255, 255, 255))
    for c, h in enumerate(heads):
        text(d, (c * W + 8, 42), [h], 15, (255, 230, 120), True)
    im = Image.fromarray(np.vstack([np.asarray(top)] + rows)); im = im.quantize(colors=int(os.environ.get('COLORS', 160)), method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE); im.save(sys.argv[1], optimize=True); print(im.size, os.path.getsize(sys.argv[1]) / 1e6, 'MB')


if __name__ == '__main__':
    main()
