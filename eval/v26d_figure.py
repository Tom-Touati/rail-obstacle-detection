"""v26d picture: variants (test), a scene and the ride; one row each: camera | holes | v25 / v26b / v26c rows with true places.   python eval/v26d_figure.py OUT.png 'FRAME=title' ...   (ride frames to show)"""
import sys
from v26b_figure import *
H_ = os.path.expanduser('~/v26'); RIDE = Package(PK + '/ride')
ROWS_ = [('test', p, None, t, c) for p, t, c in (('T1', 'Test: beam', (500, 350, 330)), ('T2', 'Test: box, 0.4 m high', (500, 350, 330)), ('T3', 'Test: thin pole', (400, 330, 520)), ('T4', 'Test: closed gate', (460, 340, 400)), ('T5', 'Test: drum', (500, 350, 330)), ('T6', 'Test: orange barrier', (460, 340, 400)))]
ROWS_ += [('test', 'T4', 382, 'WRONG PLACE, test gate at 36 m: its lowest bar hangs above the ground', (460, 340, 400)), ('test', 'T6', 360, 'LATE, test barrier: no object yet', (500, 350, 330))]
ROWS_ += [('ride', 'ride', int(i), t, (430, 320, 420)) for i, t in (x.split('=') for x in sys.argv[2:])]
rows = []
for kind, p, i, title, crop in ROWS_:
    path = dict(test=f'{H_}/test/{p}', ride=PK + '/ride')[kind]; run = f'{H_}/outd'; set_geom(); K_ = Package(path)
    if i is None:                                             # the frame where the first steady row of the object appears (or 45 m before it, if there is none)
        s_ = json.load(open(path + '/truth.json'))['objects'][0]['s']; T_ = {int(x['time_ms']): int(x['index']) for x in K_.fr}; f0 = [T_[int(x['time_ms'])] for x in csv.DictReader(open(f'{run}/v26d__{p}.csv')) if x['object_id'][0] == 'b' and abs(float(x['range_m']) + RIDE.ego.odo_at(int(x['time_ms'])) - s_) < 12]
        i = f0[0] + 4 if len(f0) > 5 else min(T_.values(), key=lambda j: abs(s_ - RIDE.odo(j) - 45)); title += ', first alarm' if len(f0) > 5 else ': MISSED'
    n = next(k for k, x in enumerate(K_.fr) if int(x['index']) == i)
    r = list(K_.run(n, n, warm=60))[-1]; t = int(K_.fr[n]['time_ms']); o = RIDE.ego.odo_at(t); ax = r['ax']; ts, lst = tiles(K_.image(n), ax, r['blobs'], r['rail'], crop); ts = [ts[0], ts[2]]; h = ts[0].height
    im = Image.new('RGB', (1600, int(h * 1.32) + 38), (255, 255, 255)); q = ImageDraw.Draw(im); bad = title.startswith(('STILL', 'FALSE', 'WRONG')) or 'MISSED' in title; q.text((6, 4), title, font=font(21, True), fill=(180, 20, 20) if bad else (10, 10, 10))
    for k, t_ in enumerate(ts): im.paste(t_.resize((520, int(h * 1.32)), Image.LANCZOS), (k * 530 + 4, 34))
    ob = json.load(open(path + '/truth.json'))['objects'] if kind != 'ride' else [dict(name=x['name'], s=x['s_label_m']) for x in json.load(open(PKG + '/eval/labels/objects.json'))['objects'] if x.get('hazard')]
    real = sorted(x['s'] - o for x in ob if 0 < x['s'] - o < 170); y = 40
    for tag, col in (('v25', (60, 90, 200)), ('v26d', (200, 30, 140))):
        f_ = f'{run}/v26d__{p}.csv'; a = [x for x in csv.DictReader(open(f_)) if int(x['time_ms']) == t and float(x['range_m']) < 175 and float(x['confidence']) >= .3 and (tag != 'v25' or x['object_id'][0] != 'b')]
        q.text((1072, y), tag, font=font(19, True), fill=col); q.text((1140, y), ',  '.join(f"{float(x['range_m']):.0f} m" + (' (blob)' if x['object_id'][0] == 'b' else '') for x in sorted(a, key=lambda x: float(x['range_m']))) or 'no alarm', font=font(19), fill=(20, 20, 20)); y += 34
    q.text((1072, y + 6), 'true', font=font(19, True), fill=(60, 60, 60)); q.text((1140, y + 6), ',  '.join(f'{z:.0f} m' for z in real) or 'nothing', font=font(19), fill=(20, 20, 20)); rows.append(np.asarray(im))
top = Image.new('RGB', (1600, 78), (25, 25, 35)); q = ImageDraw.Draw(top); q.text((8, 6), 'v26d: objects the radar does not see, far crop live', font=font(25, True), fill=(255, 255, 255))
for x, t in ((8, 'Camera'), (538, 'Holes in our rail, one colour each'), (1072, 'Alarm rows up to 175 m')): q.text((x, 46), t, font=font(18, True), fill=(255, 230, 120))
im = Image.fromarray(np.vstack([np.asarray(top)] + rows)).quantize(colors=80, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE); im.save(sys.argv[1], optimize=True); print(im.size, os.path.getsize(sys.argv[1]) / 1e6)
