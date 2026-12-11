"""v29 picture: gains and failures under stress.   python eval/v29_grid.py OUT.png"""
import sys
from v26b_draw import *
from PIL import Image, ImageDraw, ImageFont
fo = lambda s, b=True: ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans' + ('-Bold' if b else '') + '.ttf', s); path = lambda p: PK + ('/ride' if p == 'ride' else ('/stress/' if '__' in p else '/synth/') + p)
# package, object name, title, good?   (frame = fifth blob row of the object) or package, frame number, title
G = [('scenJ', 'J_beam', 'Clear day: beam', 1), ('scenI__fog', 'I_box', 'Fog: box', 1), ('scenH__night', 'H_beam', 'Night: beam, found late', 1), ('scenI__jpeg20', 'I_box', 'Strong compression: box', 1), ('scenH__dirty', 'H_beam', 'Dirty lens: beam', 1), ('scenG__dusk', 'G3_behind', 'Dusk: second person behind the first', 1), ('scenH__noise', 'H_beam', 'Noise: beam, found late', 1), ('scenI__underexp', 'I_box', 'Too dark: box', 1),
     ('ride__rain', 635, 'FALSE, real ride in rain: motor cover of switch 2', 0), ('scenI', 447, 'FALSE: motor cover of switch 1', 0), ('scenJ', 364, 'TOO FAR: beam, 4 % scene fault plus 3 m', 0), ('scenI__motion', 438, 'TOO FAR: child in motion blur, 29 m off', 0), ('scenF__roll', 290, 'TOO FAR: barrier already below the picture', 0), ('scenE', 340, 'SECOND ROW on the same spot: drum and person', 0)]
T = []
for p, who, title, good in G:
    K_ = Package(path(p)); lab = [x for x in json.load(open(K_.path + '/labels.json'))['objects'] if x.get('hazard')]; rows = [x for x in csv.DictReader(open(f'{PKG}/runs/suite/v29__{p}.csv')) if x['object_id'][0] == 'b']; ix = {int(x['time_ms']): k for k, x in enumerate(K_.fr)}
    if isinstance(who, str):
        s = next(x['s_label_m'] for x in lab if who in x['name']); c = [x for x in rows if abs(K_.ego.odo_at(int(x['time_ms'])) + float(x['range_m']) - s) < 7]; n = ix[int(c[min(4, len(c) - 1)]['time_ms'])]
    else: n = next(k for k, x in enumerate(K_.fr) if int(x['index']) == who)
    r = list(K_.run(n, n, warm=60))[-1]; t = int(K_.fr[n]['time_ms']); o = K_.ego.odo_at(t); now = [x for x in rows if int(x['time_ms']) == t]; z = float(now[0]['range_m']); ob = min(lab, key=lambda x: abs(x['s_label_m'] - o - z)); true = ob['s_label_m'] - o
    ov = overlay(K_.image(n), r['ax'], r['blobs'], r['rail'], .85); img = K_.image(n); zz = max(z, 16); v = int(min(690, r['v_h'] + P.F_FOOT / zz)); u = int(P.U_VP + float(np.interp(zz, B._zg, r['ax'].path)) * P.F_PX / zz); hw = int(min(360, max(90, 2.6 * P.F_PX / zz))); y0 = max(0, min(720 - int(1.25 * hw), v - int(.85 * hw))); x0 = max(0, min(1280 - 2 * hw, u - hw))
    im = Image.new('RGB', (796, 250 + 62), (255, 255, 255)); d = ImageDraw.Draw(im); d.text((6, 4), title, font=fo(20), fill=(10, 10, 10) if good else (185, 20, 20))
    for k, m in enumerate((img, ov)): im.paste(Image.fromarray(cv2.cvtColor(cv2.resize(m[y0:y0 + int(1.25 * hw), x0:x0 + 2 * hw], (394, 246), interpolation=cv2.INTER_CUBIC), cv2.COLOR_BGR2RGB)), (2 + k * 397, 32))
    tr = f'{ob["name"].split("_", 1)[-1].replace("+E_", " + ").replace("_", " ")} at {true:.0f} m' if abs(true - z) < 35 else 'nothing near'; d.text((6, 282), f'v16: no alarm' if good else 'new row', font=fo(18), fill=(60, 90, 200)); d.text((150, 282), f'v29: {z:.0f} m', font=fo(18), fill=(200, 30, 140)); d.text((300, 282), f'true: {tr}', font=fo(18, False), fill=(20, 20, 20)); T.append(np.asarray(im))
gap = np.full((T[0].shape[0], 8, 3), 255, np.uint8); body = np.vstack([np.hstack([T[k], gap, T[k + 1]]) for k in range(0, len(T), 2)]); top = Image.new('RGB', (1600, 70), (25, 25, 35)); d = ImageDraw.Draw(top); d.text((8, 5), 'v29 = v16 + objects the radar does not see', font=fo(26), fill=(255, 255, 255)); d.text((8, 42), 'Each pair: camera, then our rail (green) with its holes in colour. Black titles: gained. Red: wrong.', font=fo(17, False), fill=(255, 230, 120))
im = Image.fromarray(np.vstack([np.asarray(top), body])).quantize(colors=128, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE); im.save(sys.argv[1], optimize=True); print(im.size, os.path.getsize(sys.argv[1]) / 1e6)
