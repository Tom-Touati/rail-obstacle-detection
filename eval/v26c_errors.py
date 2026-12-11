"""Zoomed error images: camera | rail probability (white = sure) with the expected band.  python eval/v26c_errors.py OUT.jpg kind:where ...   kind = rec:n (sequence frame) or scenX:frame, then :row:u centre by object place
   usage: OUT.jpg seq@object@distance ... | scenC@C_block@60 ... | false:seq@frame@place"""
import sys
from v26c_seq import *
TR = json.load(open(PKG + '/eval/labels/v26c_objects_dev.json'))
IMG = [os.path.expanduser('~/v26/rg/frames'), os.path.expanduser('~/v26/rgodd/frames')]


def tile(img, rail, lab, ax, z, title, hw, up, dn):
    v = int(min(719, ax.v_h + P.F_FOOT / z)); u = int(np.interp(z, B._zg, ax.path) * P.F_PX / z + P.U_VP); px = P.F_PX / z
    x0, x1, y0, y1 = int(u - hw * px), int(u + hw * px), int(v - up * px), int(v + dn * px); pad = 400
    g = lambda m: cv2.copyMakeBorder(m, pad, pad, pad, pad, cv2.BORDER_CONSTANT)[y0 + pad:y1 + pad, x0 + pad:x1 + pad]
    a = cv2.resize(g(img), (330, 260), interpolation=cv2.INTER_CUBIC); q = cv2.applyColorMap(255 - rail, cv2.COLORMAP_HOT); b = cv2.resize(g(q), (330, 260), interpolation=cv2.INTER_NEAREST)
    sx, sy = 330 / (x1 - x0), 260 / (y1 - y0)
    for r in range(max(0, y0), min(719, y1), max(1, (y1 - y0) // 60)):
        for s in (-1, 1):
            c = ax.u[r] + s * .85 * P.F_PX / ax.Z[r]; cv2.circle(b, (int((c - x0) * sx), int((r - y0) * sy)), 1, (0, 255, 0), -1)
    t = np.hstack([a, b]); cv2.line(t, (0, int((v - y0) * sy)), (12, int((v - y0) * sy)), (0, 0, 255), 2); bar = np.zeros((22, 660, 3), np.uint8); cv2.putText(bar, title, (4, 16), 0, .5, (0, 255, 255), 1, cv2.LINE_AA)
    return np.vstack([bar, t])


def seqstate(seq, nn):
    an = geom(PARTS.get(seq, (seq,))[0]); tm = B.TrackMap(an); out = {}
    for n, (st, odo) in enumerate(frames(seq)):
        if n > max(nn): break
        rail, lab = png('rail', st), png('labels', st); ax = B.fit(rail >= 128, tm, odo, v_h=P.V_H)
        if n in nn: out[n] = (st, odo, rail, lab, ax)
    return out


T = []
for a in sys.argv[2:]:
    p, o, z = a.split('@')
    if p.startswith('scen'):
        set_geom(); pk = Package(PK + '/synth/' + p); ob = next(x for x in json.load(open(pk.path + '/truth.json'))['objects'] if x['name'] == o); i = min(range(len(pk.fr)), key=lambda i: abs(ob['s'] - pk.odo(i) - float(z)))
        r = list(pk.run(i, i, warm=25))[-1]; zz = ob['s'] - r['odo']; T.append(tile(pk.image(i), r['rail'], r['labels'], r['ax'], zz, f'{o} {zz:.0f} m', 1.6, 2.2, .8))
    else:
        fr = frames(p); s = next((x['s'] for x in TR.get(p, []) if x['name'] == o), None); s = float(o) if s is None else s; n = min(range(len(fr)), key=lambda n: abs(s - fr[n][1] - float(z)))
        geom(PARTS.get(p, (p,))[0]); st, odo, rail, lab, ax = seqstate(p, {n})[n]; im = cv2.resize(cv2.imread(next(d + '/' + st + '.jpg' for d in IMG if os.path.exists(d + '/' + st + '.jpg'))), (1280, 720)); zz = s - odo
        T.append(tile(im, rail, lab, ax, zz, f'rec {p} {o} {zz:.0f} m  ({st})', 1.6, 2.2, .8))
while len(T) % 3: T.append(np.zeros_like(T[0]))
cv2.imwrite(sys.argv[1], np.vstack([np.hstack(T[i:i + 3]) for i in range(0, len(T), 3)]), [cv2.IMWRITE_JPEG_QUALITY, 82])
