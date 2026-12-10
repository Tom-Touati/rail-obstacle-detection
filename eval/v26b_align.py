"""DEV: does the image alignment of v25 (camera rotation between frames) steady the foot distance of the blobs? scenes D and H, objects 40-160 m ahead."""
from v26b_common import *
from multiprocessing import Pool
import align25 as A25


def go(a):
    sc, name = a; pk = Package(f'{PK}/synth/{sc}'); o = next(o for o in json.load(open(pk.path + '/truth.json'))['objects'] if o['name'] == name); prev = None; e = {g: 0.0 for g in (0.0, .7, .9, .97)}; out = []
    for r in pk.run(200, len(pk.fr) - 1, warm=5):
        g = cv2.cvtColor(pk.image(r['i']), cv2.COLOR_BGR2GRAY); yaw = float(np.interp(pk.t_exp(r['i']), pk._t, [x[1] for x in pk.ins])); dy = None
        if prev is not None:
            p, q = A25.track(g, prev[0], A25.detect(g)); rr = A25.rotation(p, q, A25.foe(yaw - prev[1])); dy = None if rr is None else rr[0][1]
        res = None if dy is None else dy - (r['v_h'] - prev[2])
        for k in e:
            e[k] = k * (e[k] + res) if res is not None else 0.0
        prev = (g, yaw, r['v_h'])
        z = o['s'] - r['odo']
        if 40 < z < 160:
            c = [b for b in r['blobs'] if b['kind'] == 'blob' and abs(b['r1'] - (r['v_h'] + P.F_FOOT / z)) < 9 + .06 * P.F_FOOT / z]
            if c:
                b = max(c, key=lambda b: b['score']); out.append([z, res] + [P.F_FOOT / (b['r1'] + .5 - r['v_h'] - e[k]) - z for k in e])
    return name, out


if __name__ == '__main__':
    with Pool(3) as p:
        for name, o in p.imap(go, [('scenD', 'D_barrier'), ('scenD', 'D_drum'), ('scenH', 'H_beam')]):
            x = np.array([[np.nan if v is None else v for v in r] for r in o], float); rel = 100 * x[:, 2:] / x[:, :1]
            d = np.diff(rel, axis=0)
            print(name, len(x), 'foot distance error: spread (% of distance, robust sd) per decay 0 / .7 / .9 / .97:', (1.4826 * np.nanmedian(np.abs(rel - np.nanmedian(rel, 0)), 0)).round(2), 'frame to frame', (1.4826 * np.nanmedian(np.abs(d), 0)).round(2), 'shift residual px sd', np.nanstd(x[:, 1]).round(2))
