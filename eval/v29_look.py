"""Zoomed pictures of wrong blob rows: camera | holes, with the reported and the true place.   python eval/v29_look.py OUT.jpg pkg:frame:id[=title] ..."""
import sys
from v26b_draw import *
from v26c_own import GATE
T = []; path = lambda p: PK + ('/ride' if p == 'ride' else ('/stress/' if '__' in p else '/synth/') + p)
for a in sys.argv[2:]:
    p, i, bid = a.split(':'); i = int(i); K_ = Package(path(p)); n = next(k for k, x in enumerate(K_.fr) if int(x['index']) == i); r = list(K_.run(n, n, warm=60))[-1]; t = int(K_.fr[n]['time_ms']); o = K_.ego.odo_at(t)
    row = next((x for x in csv.DictReader(open(f'{PKG}/runs/suite/v29__{p}.csv')) if int(x['time_ms']) == t and x['object_id'] == bid), None); ob = [(x['s_label_m'] - o, x['name']) for x in json.load(open(K_.path + '/labels.json'))['objects'] if x.get('hazard') and x['s_label_m'] - o > -2]
    z = float(row['range_m']) if row else 60.0; near = min(ob, key=lambda x: abs(x[0] - z), default=(0, '-')); img = K_.image(n); ov = overlay(img, r['ax'], r['blobs'], r['rail'], .8)
    v = int(min(700, r['v_h'] + P.F_FOOT / max(z, 16))); u = int(P.U_VP + float(np.interp(z, B._zg, r['ax'].path)) * P.F_PX / z); hw = int(min(330, max(80, 2.4 * P.F_PX / z))); y0 = max(0, min(720 - int(1.2 * hw), v - int(.8 * hw))); x0 = max(0, min(1280 - 2 * hw, u - hw))
    c = [cv2.resize(m[y0:y0 + int(1.2 * hw), x0:x0 + 2 * hw], (300, 180), interpolation=cv2.INTER_CUBIC) for m in (img, ov)]; y = int((v - y0) * 180 / (1.2 * hw)); cv2.line(c[1], (0, y), (14, y), (0, 0, 255), 2)
    bar = np.zeros((36, 600, 3), np.uint8); cv2.putText(bar, f'{p} {i}', (4, 14), 0, .45, (0, 255, 255), 1, cv2.LINE_AA); cv2.putText(bar, f"reported {z:.0f} m, nearest object {near[1]} {near[0]:.0f} m" if row else 'no row in this frame', (4, 30), 0, .45, (255, 255, 255), 1, cv2.LINE_AA); T.append(np.vstack([bar, np.hstack(c)]))
while len(T) % 3: T.append(np.zeros_like(T[0]))
cv2.imwrite(sys.argv[1], np.vstack([np.hstack(T[i:i + 3]) for i in range(0, len(T), 3)]), [cv2.IMWRITE_JPEG_QUALITY, 80])
