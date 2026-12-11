"""result picture: newer frame | older frame laid over it as flat ground | difference | verdict. rows.json: [[heading, seq, place, lateral, band, ratio, headline, small text, colour], ...]
usage: grid.py tag_rg tag_ride rows.json out.png"""
import sys
from final import *; import view as VW
from PIL import Image, ImageDraw, ImageFont
W, Hh = 400, 186
def font(n, b=False): return ImageFont.truetype('C:/Windows/Fonts/' + ('arialbd.ttf' if b else 'arial.ttf'), n)
def row(tag, r):
    head, n, S, lat, b, ratio, line, small, col = r[:9]; G = seq(n); o = load(tag, n); q = [x for x in o if x['b'] == b and x['q']['ok'] and G.bands[b][0] <= S - G.odo[x['k']] < G.bands[b][1]]; z0 = r[9] if len(r) > 9 else np.sqrt(np.prod(G.bands[b]))
    x = min(q, key=lambda x: abs(x['r'] - ratio) * 100 + abs(S - G.odo[x['k']] - z0) / z0); half = r[10] if len(r) > 10 else 1.9
    A, F, U, (z, N, M, w, foot) = VW.crops(G, x, S, lat, half=half, colour=True); a = A.mean(2); f = VW.norm(a, F.mean(2)); D = np.clip(128 + 1.8 * (a - f), 0, 255)
    im = Image.new('RGB', (4 * W, Hh), 'white'); d = ImageDraw.Draw(im); h0 = int(.62 * M); t = int(W * M / N); cut = (t - Hh) // 2
    A = A * 1.3; F = F * 1.3; a = A.mean(2)
    for i, q in enumerate((A, np.clip((F - F.mean((0, 1))) * (a.std() / (F.mean(2).std() + 1e-3)) + A.mean((0, 1)), 0, 255), np.dstack([D] * 3))):
        p = cv2.resize(np.clip(q, 0, 255).astype(np.uint8), (W - 6, t), interpolation=cv2.INTER_CUBIC)[..., ::-1]; c = max(0, min(t - Hh, cut + 14)); im.paste(Image.fromarray(p[c:c + Hh - 4]), (i * W, 0)); y = int(.62 * t) - c; e = (W - 6) / (2 * half); hw = .45 * e * r[11] if len(r) > 11 else .55 * e; hh = r[12] * e if len(r) > 12 else .5 * e
        for k in (0, 1): d.rectangle([i * W + (W - 6) / 2 - hw - k, y - hh - k, i * W + (W - 6) / 2 + hw + k, y + k], outline=(255, 190, 0))
    x0 = 3 * W + 8; d.text((x0, 6), head, fill='black', font=font(22, True)); y = 38
    d.text((x0, y), '%.0f m ahead; older frame %.0f m farther' % (z, x['d']), fill=(90, 90, 90), font=font(17)); y += 28
    d.rectangle([x0, y, x0 + W - 22, y + 34], fill={'g': (28, 120, 60), 'r': (190, 40, 40), 'n': (90, 90, 90)}[col]); d.text((x0 + 8, y + 5), line, fill='white', font=font(20, True)); y += 44
    for s in wrap(small, font(18), W - 22): d.text((x0, y), s, fill='black', font=font(18)); y += 22
    return im
def wrap(s, f, w):
    o = ['']
    for q in s.split():
        if f.getlength(o[-1] + ' ' + q) > w: o.append(q)
        else: o[-1] = (o[-1] + ' ' + q).strip()
    return o
if __name__ == '__main__':
    J = json.load(open(sys.argv[3], encoding='utf-8')); R = []
    for r in J['rows']:
        if isinstance(r, str): i = Image.new('RGB', (4 * W, 40), (235, 238, 242)); ImageDraw.Draw(i).text((8, 7), r, fill='black', font=font(22, True)); R.append(i)
        else: R.append(row(sys.argv[1] if r[1].startswith('rg') else sys.argv[2], r))
    h, b = J['title'].split('|'); T = [h] + wrap(b, font(24), 4 * W - 16); top = Image.new('RGB', (4 * W, 34 * len(T) + 44), 'white'); d = ImageDraw.Draw(top)
    for i, s in enumerate(T): d.text((8, 6 + 34 * i), s, fill='black', font=font(26, True) if i == 0 else font(24))
    for i, s in enumerate(('newer frame', 'older frame, laid over as flat ground', 'difference (grey = fits flat)', 'verdict')): d.text((i * W + 8, 34 * len(T) + 14), s, fill=(60, 60, 60), font=font(20, True))
    R = [top] + R; im = Image.new('RGB', (4 * W, sum(r.height for r in R)), 'white'); y = 0
    for r in R: im.paste(r, (0, y)); y += r.height
    im = im.quantize(56, method=Image.MEDIANCUT, dither=Image.NONE); im.save(sys.argv[4], optimize=True); print(im.size, os.path.getsize(sys.argv[4]) / 1e6)
