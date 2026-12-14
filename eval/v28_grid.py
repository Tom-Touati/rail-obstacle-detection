"""Picture of eval/out/v28_plan.md: confidence over distance for v16, v25, v28 next to the zoomed picture at the frame where v25 and v28 differ most (object at 100-700 m).
    python eval/v28_grid.py --dirs v16=<dir> v25=<dir> v28=<dir> --synth <dir with scenA> --spots real_spots.json --out v28_grid.png      (files <version>__<scene>.csv, debug of v28)"""
import argparse, csv, json, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
PKG = os.path.abspath(os.path.join(os.path.dirname(__file__), '..')); sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.join(PKG, 'solution_v28')]
import own_eval as OE   # noqa: E402
import params as P      # noqa: E402
F = lambda s, b=False: ImageFont.truetype('C:/Windows/Fonts/' + ('segoeuib.ttf' if b else 'segoeui.ttf'), s)
COL = dict(v16='#6b7079', v25='#eb6834', v28='#2a78d6'); INK, SUB, LINE = '#14161a', '#5a5f66', '#d9dce1'


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--dirs', nargs=3); [ap.add_argument('--' + k) for k in ('synth', 'spots', 'out')]; a = ap.parse_args(); DIR = dict(x.split('=', 1) for x in a.dirs)
    ins, *_ = OE.load_ins(); TI, OD = np.array(ins['t'], float), np.array(ins['odo']); odo = lambda t: float(np.interp(t, TI, OD)); SP = json.load(open(a.spots, encoding='utf-8'))
    lab = {o['name']: o['s_label_m'] for o in json.load(open(os.path.join(PKG, 'eval/labels/objects.json'), encoding='utf-8'))['objects']}; A = os.path.join(a.synth, 'scenA'); echo = next(o['s_label_m'] for o in json.load(open(A + '/labels.json', encoding='utf-8'))['objects'] if o['class'] == 'phantom')
    R = [('Ride: nearer person', 'alarm is right', 'ride', PKG, 'person_near', lab['person_near'], 1.7), ('Ride: farther person', 'alarm is right', 'ride', PKG, 'person_far', lab['person_far'], 1.7), ('Ride: switch 2', 'no hazard: alarm is false', 'ride', PKG, None, lab['turnout_2'], .6),
         ('Ride: tripod', 'a real obstacle, hidden behind the persons', 'ride', PKG, 'tripod', lab['tripod'], 1.6), ('Scene A: echo on empty track', 'nothing there: alarm is false', 'scenA', A, None, echo, 1.)]
    W, RH, X0, CW, PX, PW = 1600, 330, 90, 900, 1130, 440; im = Image.new('RGB', (W, 150 + RH * len(R) + 50), 'white'); d = ImageDraw.Draw(im); x = 20
    d.text((20, 10), 'How sure each version is, over the distance to the object', fill=INK, font=F(34, True)); info = []
    for v, t in (('v16', 'v16 (submitted)'), ('v25', 'v25 (current leader)'), ('v28', 'v28')):
        d.line([x, 80, x + 40, 80], fill='#b4b8bf' if v == 'v16' else COL[v], width=12 if v == 'v16' else 6); d.text((x + 50, 64), t, fill=INK, font=F(23)); x += 80 + int(d.textlength(t, font=F(23)))
    d.text((x + 10, 64), 'Alarm from 30 % (dashed line). Dots: called a person.', fill=SUB, font=F(23))
    for i, (nm, what, sc, pkg, spot, s, h) in enumerate(R):
        y0 = 120 + i * RH; top, bot = y0 + 48, y0 + RH - 46; d.text((20, y0), nm, fill=INK, font=F(26, True)); d.text((30 + d.textlength(nm, font=F(26, True)), y0 + 5), what, fill=SUB, font=F(20)); fx = lambda z: X0 + (700 - z) / 600 * CW; fy = lambda p: bot - p * (bot - top)
        for p in (0, .5, 1): d.line([X0, fy(p), X0 + CW, fy(p)], fill=LINE); d.text((X0 - 62, fy(p) - 13), f'{100 * p:.0f} %', fill=SUB, font=F(19))
        for k in range(0, CW, 16): d.line([X0 + k, fy(.3), X0 + k + 8, fy(.3)], fill='#8a8f98', width=2)
        for z in range(100, 701, 100): d.text((fx(z) - 18, bot + 6), f'{z}' + (' m' if z == 700 else ''), fill=SUB, font=F(19))
        fr = [(int(r['time_ms']), os.path.join(pkg, 'frames', os.path.basename(r['file']))) for r in csv.DictReader(open(os.path.join(pkg, 'frames.csv'), encoding='utf-8'))]; C = {}
        for v in COL:
            Q = OE.load_rows(os.path.join(DIR[v], f'{v}__{sc}.csv')); c = []
            for t, _ in fr:
                z = s - odo(t); m = [r for r in Q.get(t, []) if z > 0 and abs(r['range_m'] - z) <= OE.gate(z) and (sc == 'ride' and abs(r['range_m'] - z) <= min(abs(r['range_m'] - (q - odo(t))) for q in lab.values()) + 1e-6 or sc != 'ride')]; m = max(m, key=lambda r: r['confidence'], default=None)
                c.append((z, m['confidence'] if m else 0., bool(m) and m['class'] == 'person'))
            C[v] = c; pts = [(fx(z), fy(p)) for z, p, _ in c if 100 <= z <= 700]; d.line(pts, fill='#b4b8bf' if v == 'v16' else COL[v], width=9 if v == 'v16' else 3, joint='curve')
            for z, p, per in c[::6]:
                if per and 100 <= z <= 700: d.ellipse([fx(z) - 5, fy(p) - 5, fx(z) + 5, fy(p) + 5], fill=COL[v], outline='white', width=1)
        k = max((k for k, c in enumerate(C['v25']) if 100 <= c[0] <= 700), key=lambda k: abs(C['v25'][k][1] - C['v28'][k][1])); z = C['v25'][k][0]; d.line([fx(z), top, fx(z), bot], fill=INK, width=2); t, f = fr[k]; info.append((nm, round(z)))
        zc = s - odo(t - P.FRAME_LATENCY_MS); hp = P.F_PX * h / zc; D = next(q for q in json.load(open(os.path.join(DIR['v28'], f'v28__{sc}.debug.json'), encoding='utf-8')) if q['time_ms'] == t); u, v_ = (SP[spot][k] if spot else (P.U_VP, D['v_h'] + P.F_TIMES_H / zc))
        PH = RH - 78; cw = max(60., 4 * P.F_PX * 1.7 / zc); ch = cw * PH / PW; b = (u - cw / 2, v_ - .6 * ch - .3 * hp, u + cw / 2, v_ + .4 * ch - .3 * hp); im.paste(Image.open(f).convert('RGB').resize((PW, PH), Image.BICUBIC, box=b), (PX, y0 + 2)); g = PW / cw
        d.rectangle([PX + PW / 2 - .3 * hp * g - 4, y0 + 2 + (v_ - hp - b[1]) * g - 4, PX + PW / 2 + .3 * hp * g + 4, y0 + 2 + (v_ - b[1]) * g + 4], outline='#ffd400', width=3)
        d.text((PX, y0 + PH + 8), f'{z:.0f} m: ' + ', '.join(f"{v} {100 * C[v][k][1]:.0f} %" for v in COL), fill=INK, font=F(22, True))
    d.text((20, im.height - 40), 'Picture: the frame where v25 and v28 differ most (black line in the chart), chosen by rule. Yellow box: where the object stands. 0 % = not reported.', fill=SUB, font=F(20)); im.save(a.out, optimize=True); n = 256
    while os.path.getsize(a.out) > 2e6 and n >= 64: im.quantize(n, dither=Image.Dither.NONE).save(a.out, optimize=True); n //= 2
    print(im.size, os.path.getsize(a.out), info)


if __name__ == '__main__':
    main()
