"""Picture grid v16 / v25 / v27 by the rule frozen in eval/out/v27_prereg.md -> runs/v27/v27_grid.png (about 1600 px wide, <= 2 MB).
    python eval/v27_grid.py --runs runs/v27 --cand v27 --v16 <dir with v16__ride.csv, v16__scenX.csv> --synth <folder with scenA...> --out runs/v27/v27_grid.png [--spots real_spots.json]
--spots: picture positions (column, row) of the ride's persons and tripod per frame, as made by tools/error_explorer/real_spots.py (only for drawing)."""
import argparse, csv, json, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
PKG = os.path.abspath(os.path.join(os.path.dirname(__file__), '..')); sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.join(PKG, 'solution_v27')]
import own_eval as OE   # noqa: E402
import params as P      # noqa: E402
F = lambda s, b=False: ImageFont.truetype(('C:/Windows/Fonts/' + ('segoeuib.ttf' if b else 'segoeui.ttf')) if os.name == 'nt' else 'DejaVuSans' + ('-Bold' if b else '') + '.ttf', s)
H = dict(person_near=1.7, person_far=1.7, tripod=1.6, turnout_2=.6); W, TW, TH, L, G = 1600, 320, 240, 190, 12
RED, GREEN, GREY = '#d7263d', '#1a7f37', '#5a5f66'


def frames(pkg):
    return [(int(r['time_ms']), os.path.join(pkg, 'frames', os.path.basename(r['file']))) for r in csv.DictReader(open(os.path.join(pkg, 'frames.csv'), encoding='utf-8'))]


def main():
    ap = argparse.ArgumentParser(); [ap.add_argument('--' + k) for k in ('runs', 'cand', 'v16', 'synth', 'out', 'spots')]; a = ap.parse_args()
    ins, *_ = OE.load_ins(); TI, OD = np.array(ins['t'], float), np.array(ins['odo']); odo = lambda t: float(np.interp(t, TI, OD))
    path = lambda v, s: os.path.join(a.v16 if v == 'v16' else a.runs, f'{v}__{s}.csv'); V = ['v16', 'v25', a.cand]
    lab = {o['name']: o for o in json.load(open(os.path.join(PKG, 'eval/labels/objects.json'), encoding='utf-8'))['objects']}; ride = frames(PKG); rows = []
    near = lambda n, z: min(range(len(ride)), key=lambda i: abs(lab[n]['s_label_m'] - odo(ride[i][0]) - z))
    for n, nm in (('person_near', 'Nearer person'), ('person_far', 'Farther person')):
        rows += [(nm, 'ride', PKG, ride[near(n, z)], lab[n]['s_label_m'], H[n]) for z in (700, 550, 400)]
    R = {v: OE.load_rows(path(v, 'ride')) for v in V}; s = lab['tripod']['s_label_m']
    ok = [any(r['confidence'] >= .3 and abs(r['range_m'] - (s - odo(t))) <= OE.gate(s - odo(t)) for r in R[a.cand].get(t, [])) for t, _ in ride]
    i = next((i for i in range(len(ok) - 4) if ok[i] and sum(ok[i:i + 5]) >= 4), near('tripod', 400)); rows.append(('Tripod, first steady alarm of ' + a.cand, 'ride', PKG, ride[i], s, H['tripod']))
    rows.append(('Switch 2 (no hazard)', 'ride', PKG, ride[near('turnout_2', 300)], lab['turnout_2']['s_label_m'], H['turnout_2'])); best = (0, None)
    for c in 'ABCDEFGHIJ':                                       # longest false-alarm episode of the candidate (same place, gaps <= 1 s)
        d = os.path.join(a.synth, 'scen' + c); fr = frames(d); O = json.load(open(os.path.join(d, 'labels.json'), encoding='utf-8'))['objects']; Q = OE.load_rows(path(a.cand, 'scen' + c)); ep = {}
        for k, (t, _) in enumerate(fr):
            for r in Q.get(t, []):
                m = min(((abs(r['range_m'] - (o['s_label_m'] - odo(t))), o['hazard']) for o in O if o['s_label_m'] > odo(t) and abs(r['range_m'] - (o['s_label_m'] - odo(t))) <= OE.gate(o['s_label_m'] - odo(t))), default=(0, False))
                if r['confidence'] >= .3 and not m[1]:
                    e = ep.setdefault(r['object_id'], []); (e.append([]) if not e or k - e[-1][-1][0] > 5 else None); e[-1].append((k, r['range_m'] + odo(t)))
        for e in (x for v in ep.values() for x in v):
            if len(e) > best[0]:
                k, so = e[len(e) // 2]; best = (len(e), (f'False alarm, synthetic scene {c}', 'scen' + c, d, fr[k], so, 1.0))
    if best[1]:
        rows.append(best[1])
    SP = json.load(open(a.spots, encoding='utf-8')) if a.spots else {}; KEY = {'Nearer person': 'person_near', 'Farther person': 'person_far', 'Tripod,': 'tripod'}
    head, cap, RH = 112, 0, TH + 18; im = Image.new('RGB', (W, head + RH * len(rows) + 40), 'white'); d = ImageDraw.Draw(im); CW = (W - L - TW - 2 * G) // 3
    d.text((14, 8), 'What each version reports at the same place and moment', fill='#111', font=F(34, True)); X = [L + TW + 2 * G + k * CW for k in range(3)]
    for x, t in zip([14, L] + X, ['Place', 'Picture (zoomed)', 'v16 (submitted)', 'v25 (current leader)', a.cand]):
        d.text((x, 66), t, fill='#111', font=F(25, True))
    for i, (nm, sc, pkg, (t, f), so, h) in enumerate(rows):
        y = head + i * RH; z = so - odo(t); z_cam = so - odo(t - P.FRAME_LATENCY_MS); D = json.load(open(os.path.join(a.runs, f'{a.cand}__{sc}.debug.json'), encoding='utf-8')); q = next(x for x in D if x['time_ms'] == t); hp = P.F_PX * h / z_cam; v = (q['v_h'] or P.V_H) + P.F_TIMES_H / z_cam
        key = next((v_ for k_, v_ in KEY.items() if nm.startswith(k_)), None); uc = P.U_VP
        if key in SP and sc == 'ride':
            uc, v = SP[key][next(k for k, x in enumerate(ride) if x[0] == t)]
        pic = Image.open(f).convert('RGB'); cw = max(64., 3.2 * P.F_PX * 1.7 / z_cam); ch = cw * TH / TW; b = (uc - cw / 2, v - ch * .62 - hp * .3, uc + cw / 2, v + ch * .38 - hp * .3); im.paste(pic.resize((TW, TH), Image.BICUBIC, box=b), (L, y)); m = TW / cw
        d.rectangle([L + TW / 2 - .3 * hp * m - 5, y + (v - hp - b[1]) * m - 5, L + TW / 2 + .3 * hp * m + 5, y + (v - b[1]) * m + 5], outline='#ffd400', width=3)
        words, ln, yy = nm.split(), '', y + 4
        for w in words + ['']:
            if not w or d.textlength(ln + ' ' + w, font=F(23, True)) > L - 22:
                d.text((14, yy), ln.strip(), fill='#111', font=F(23, True)); yy += 28; ln = ''
            ln += ' ' + w
        d.text((14, yy + 2), f'{z:.0f} m ahead', fill='#111', font=F(22)); bad_place = nm.startswith(('Switch', 'False'))
        for x, ver in zip(X, V):
            c = [r for r in OE.load_rows(path(ver, sc)).get(t, []) if abs(r['range_m'] - z) <= OE.gate(z)]; r = max(c, key=lambda r: r['confidence'], default=None)
            al = r is not None and r['confidence'] >= .3; good = al != bad_place; col = (GREEN if good else RED) if (al or not bad_place) else GREEN
            d.rectangle([x, y, x + CW - G, y + TH], fill='#f4f5f7', outline=col, width=4)
            d.text((x + 14, y + 14), 'ALARM' if al else ('Reported, no alarm' if r else 'Nothing reported'), fill=col, font=F(27, True))
            if r:
                d.text((x + 14, y + 60), f"“{r['class']}”", fill='#111', font=F(25)); d.text((x + 14, y + 96), f"{100 * r['confidence']:.0f} % sure", fill='#111', font=F(25)); d.text((x + 14, y + 132), f"at {r['range_m']:.0f} m", fill=GREY, font=F(22))
            d.text((x + 14, y + TH - 42), ('right' if good else ('missed' if not bad_place else 'false alarm')), fill=col, font=F(23, True))
    d.text((14, im.height - 34), 'Yellow box: where the object stands. Alarm = 30 % sure or more. Places were chosen by a rule fixed before the runs.', fill=GREY, font=F(20))
    im.save(a.out, optimize=True); n = 256
    while os.path.getsize(a.out) > 2e6 and n >= 64:
        im.quantize(n, dither=Image.Dither.NONE).save(a.out, optimize=True); n //= 2
    print(im.size, os.path.getsize(a.out), [(r[0], r[1], r[3][0], round(r[4] - odo(r[3][0]))) for r in rows], 'episode frames', best[0])


if __name__ == '__main__':
    main()
