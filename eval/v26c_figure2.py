"""v26c picture: variants (test), a scene and the ride; one row each: camera | holes | v25 / v26b / v26c rows with true places.   python eval/v26c_figure2.py OUT.png"""
import sys
from v26b_figure import *
H_ = os.path.expanduser('~/v26'); RIDE = Package(PK + '/ride')
ROWS_ = [('var', 'C2', 196, 'CHECK C2: drum, person 4 m behind beside it: both reported now', (560, 360, 230)), ('var', 'C4', 246, 'CHECK C4: person, drum 10 m behind', (560, 360, 230)), ('var', 'C6', 300, 'CHECK C6: two persons 3 m apart', (560, 370, 230)), ('var', 'C1', 290, 'CHECK C1: person behind the barrier, feet hidden: no second row', (560, 360, 230)),
         ('var', 'C3', 292, 'CHECK C3: one person alone: one row', (560, 360, 230)), ('syn', 'scenF', 296, 'Seen scene F: the double row of v26b is gone', (560, 360, 230)), ('syn', 'scenE', 340, 'Seen scene E: person and drum side by side, both reported', (540, 360, 260)),
         ('ride', 'ride', 670, 'STILL WRONG, real ride 670: person reported twice, second row 16 m too near', (520, 330, 300)), ('ride', 'ride', 621, 'FALSE, real ride 621: object at 54 m where the switch is (3 frames)', (430, 330, 440)), ('ride', 'ride', 763, 'WRONG, real ride 763: hole cut off by the picture edge (near person) read as 30 m', (380, 300, 560))]
rows = []
for kind, p, i, title, crop in ROWS_:
    path = dict(var=f'{H_}/var/{p}', syn=f'{PK}/synth/{p}', ride=PK + '/ride')[kind]; run = dict(var=f'{H_}/runv', syn=f'{H_}/runsc', ride=f'{H_}/rep')[kind]; set_geom(); K_ = Package(path); n = next(k for k, x in enumerate(K_.fr) if int(x['index']) == i)
    r = list(K_.run(n, n, warm=60))[-1]; t = int(K_.fr[n]['time_ms']); o = RIDE.ego.odo_at(t); ax = r['ax']; ts, lst = tiles(K_.image(n), ax, r['blobs'], r['rail'], crop); ts = [ts[0], ts[2]]; h = ts[0].height
    im = Image.new('RGB', (1600, int(h * 1.32) + 38), (255, 255, 255)); q = ImageDraw.Draw(im); bad = title.startswith(('STILL', 'FALSE', 'WRONG')); q.text((6, 4), title, font=font(21, True), fill=(180, 20, 20) if bad else (10, 10, 10))
    for k, t_ in enumerate(ts): im.paste(t_.resize((520, int(h * 1.32)), Image.LANCZOS), (k * 530 + 4, 34))
    ob = json.load(open(path + '/truth.json'))['objects'] if kind != 'ride' else [dict(name=x['name'], s=x['s_label_m']) for x in json.load(open(PKG + '/eval/labels/objects.json'))['objects'] if x.get('hazard')]
    real = sorted(x['s'] - o for x in ob if 0 < x['s'] - o < 170); y = 40
    for tag, col in (('v25', (60, 90, 200)), ('v26b', (150, 80, 160)), ('v26c', (200, 30, 140))):
        f_ = f'{run}/{tag}__{p}.csv' if os.path.exists(f'{run}/{tag}__{p}.csv') else f'{run}/v26c__{p}.csv'; a = [x for x in csv.DictReader(open(f_)) if int(x['time_ms']) == t and float(x['range_m']) < 175 and float(x['confidence']) >= .3 and (tag != 'v25' or x['object_id'][0] != 'b')]
        q.text((1072, y), tag, font=font(19, True), fill=col); q.text((1140, y), ',  '.join(f"{float(x['range_m']):.0f} m" + (' (blob)' if x['object_id'][0] == 'b' else '') for x in sorted(a, key=lambda x: float(x['range_m']))) or 'no alarm', font=font(19), fill=(20, 20, 20)); y += 34
    q.text((1072, y + 6), 'true', font=font(19, True), fill=(60, 60, 60)); q.text((1140, y + 6), ',  '.join(f'{z:.0f} m' for z in real) or 'nothing', font=font(19), fill=(20, 20, 20)); rows.append(np.asarray(im))
top = Image.new('RGB', (1600, 78), (25, 25, 35)); q = ImageDraw.Draw(top); q.text((8, 6), 'v26c: a hole on a body that is reported already is no second object', font=font(25, True), fill=(255, 255, 255))
for x, t in ((8, 'Camera'), (538, 'Holes in our rail, one colour each'), (1072, 'Alarm rows up to 175 m')): q.text((x, 46), t, font=font(18, True), fill=(255, 230, 120))
im = Image.fromarray(np.vstack([np.asarray(top)] + rows)).quantize(colors=112, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE); im.save(sys.argv[1], optimize=True); print(im.size, os.path.getsize(sys.argv[1]) / 1e6)
