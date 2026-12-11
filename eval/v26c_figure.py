"""v26b picture: camera | expected rail (seen / missing) | blobs | what v25 and v26b report.   python eval/v26c_figure.py OUT.png RUNDIR"""
import sys
from v26b_figure import *
from v26c_seq import *
ROWS_ = [('scenJ', 110, 'J_beam', 'Test scene J: beam across both rails, 110 m', (500, 360, 300)), ('scenF', 140, 'R3_barrier', 'Test scene F: orange barrier, 140 m', (560, 360, 230)), ('scenJ', 45, 'J_pole', 'Test scene J: thin pole, 45 m', (400, 330, 520)),
         ('57a', 8.5, 'closed gate', 'Outside, real: closed gate across the track, 9 m', (330, 100, 620)), ('57b', 11, 'closed gate', 'Outside, real: the gate again, 11 m', (330, 100, 620)), ('43', 7.5, 'person lying', 'Outside, real: person lying in a curve, 8 m', (380, 130, 620)),
         ('43', 21, 'person lying', 'MISSED: the same person at 21 m, network sure of rail', (480, 110, 400)), ('57a', 24, 'closed gate', 'LATE: gate at 24 m, hole is there, too few sightings yet', (430, 90, 430)), ('scenE', 100, 'E_small', 'MISSED (test scene E): small grey block, 100 m', (520, 360, 260)), ('scenF', 60, 'R4_block', 'MISSED (test scene F): grey block, 60 m', (450, 350, 420)),
         ('scenF', 112, 'R2_person_a', 'WRONG PLACE (test scene F): second row 13 m behind the person', (540, 360, 250)), ('57a', 285.0, None, 'Clear: real switch (outside): nothing reported', (330, 100, 620)), ('57b', 90.0, None, 'Clear: real curve (outside): nothing reported', (330, 100, 620))]
GT = json.load(open(PKG + '/eval/labels/v26c_objects_check.json')); run_ = sys.argv[2]; CH = {(r['seq'], r['n']): r for r in json.load(open(PKG + '/eval/out/v26c/CHECK.json'))}
IMG = [os.path.expanduser('~/v26/rg/frames'), os.path.expanduser('~/v26/rgodd/frames')]; rows = []
for p, z, name, title, crop in ROWS_:
    if p.startswith('scen'):
        set_geom(); pk = Package(PK + '/synth/' + p); o = next(x for x in json.load(open(pk.path + '/truth.json'))['objects'] if x['name'] == name); i = min(range(len(pk.fr)), key=lambda i: abs(o['s'] - pk.odo(i) - z)); r = list(pk.run(i, i, warm=60))[-1]
        ax, bl, rail, img, true = r['ax'], r['blobs'], r['rail'], pk.image(i), o['s'] - pk.ego.odo_at(int(pk.fr[i]['time_ms'])); t = int(pk.fr[i]['time_ms']); out = []
        for tag, nm in (('v25', 'v25'), ('v26b', 'v26b')):
            a = [x for x in csv.DictReader(open(f'{run_}/{tag}__{p}.csv')) if int(x['time_ms']) == t and abs(float(x['range_m']) - true) < 22]; new = [x for x in a if x['object_id'][0] == 'b']
            if tag == 'v25': out.append((nm, [f"{float(x['range_m']):.0f} m, {100 * float(x['confidence']):.0f} %" + (' (no alarm)' if float(x['confidence']) < .3 else '') for x in a] or ['nothing']))
            else: out.append(('new object', [f"{float(x['range_m']):.0f} m, {100 * float(x['confidence']):.0f} %" for x in new] or ['none']))
        out.append(('true distance', [f'{true:.0f} m']))
    else:
        fr = frames(p); s = next((x['s'] for x in GT.get(p, []) if x['name'] == name), z + 20); d = z if name else 20; n = min(range(len(fr)), key=lambda n: abs(s - fr[n][1] - d)); an = geom(PARTS.get(p, (p,))[0]); L = B.BlobLayer(THING, C._person_lut); L.tm = B.TrackMap(an)
        for st, odo in fr[:n + 1]: rail = png('rail', st); L.frame(png('labels', st), rail, P.V_H, odo, 0)
        ax, bl = L.ax, [dict(b, kind='blob') for b in L.blobs]; img = cv2.resize(cv2.imread(next(q + '/' + st + '.jpg' for q in IMG if os.path.exists(q + '/' + st + '.jpg'))), (1280, 720)); c = CH[(p, n)]
        out = [('v25', [f"{x['range_m']:.0f} m person" for x in c['person']] or ['nothing']), ('new object', [f"{x['range_m']:.1f} m, 60 %" for x in c['alone']] or ['none'])] + ([('true distance', [f'{s - odo:.1f} m'])] if name else [])
    ts, lst = tiles(img, ax, bl, rail, crop); h = ts[0].height; im = Image.new('RGB', (4 * W, h + 62), (255, 255, 255)); q = ImageDraw.Draw(im); bad = title.split(':')[0].split(' ')[0] in ('MISSED', 'LATE', 'WRONG'); q.text((6, 4), title, font=font(20, True), fill=(180, 20, 20) if bad else (10, 10, 10))
    for k, t_ in enumerate(ts): im.paste(t_, (k * W + 3, 32))
    y = h + 36
    for col, b, _ in lst[:1]: q.rectangle((6 + 2 * W, y + 4, 18 + 2 * W, y + 16), fill=col); q.text((24 + 2 * W, y), what(b)[:60], font=font(16), fill=(20, 20, 20))
    y = 40
    for k, (a, v) in enumerate(out):
        q.text((3 * W + 10, y), a, font=font(18, True), fill=[(60, 90, 200), (200, 30, 140), (60, 60, 60)][k]); y += 25
        for x in v[:2]: q.text((3 * W + 24, y), x, font=font(19), fill=(20, 20, 20)); y += 26
        y += 8
    rows.append(np.asarray(im))
top = Image.new('RGB', (4 * W, 88), (25, 25, 35)); q = ImageDraw.Draw(top); q.text((8, 6), 'v26b: a hole in our rail that stays at one place becomes an object, without radar   (3 of 4 marks met)', font=font(22, True), fill=(255, 255, 255))
for c, t in enumerate(['Camera', 'Expected rail: green seen, red missing, grey not judged', 'Separate holes, size in metres', 'What is reported']): text(q, (c * W + 8, 40), [t], 15, (255, 230, 120), True)
im = Image.fromarray(np.vstack([np.asarray(top)] + rows)).quantize(colors=128, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE); im.save(sys.argv[1], optimize=True); print(im.size, os.path.getsize(sys.argv[1]) / 1e6)
