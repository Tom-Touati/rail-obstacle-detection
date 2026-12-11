"""v26b: travel of the train between the frames of a RailGoerl24 recording, from the ballast texture seen from above (no odometer exists there).
    python eval/v26c_odo.py OUT.json rec [rec ...]      -> {rec: {stems, odo (m, + = towards the camera's view), ncc}}"""
import glob, sys
from v26b_common import *
IMG = [os.path.expanduser('~/v26/rg/frames'), os.path.expanduser('~/v26/rgodd/frames')]
f = json.load(open(PKG + '/eval/out/cue_refit_geometry.json'))['f_px']; V = json.load(open(PKG + '/eval/labels/v26c_geometry.json'))
DZ_, XS = 0.02, np.arange(-1.6, 1.6, .02); Z0, Z1 = 4.3, 13.0


def above(st, g):
    p = next(d + '/' + st + '.jpg' for d in IMG if os.path.exists(d + '/' + st + '.jpg')); im = cv2.resize(cv2.imread(p, 0), (1280, 720), interpolation=cv2.INTER_AREA)
    z = np.arange(Z0, Z1, DZ_); v = g['v_h'] + f * g['h'] / z; u = g['u_vp'] + (g['x0'] + g['th'] * z)[:, None] * f / z[:, None] + XS[None, :] * f / z[:, None] if isinstance(g['th'], np.ndarray) else g['u_vp'] + (g['x0'] + g['th'] * z + XS[:, None]).T * (f / z)[:, None]
    r = cv2.remap(im, u.astype(np.float32), np.repeat(v[:, None], len(XS), 1).astype(np.float32), cv2.INTER_LINEAR).astype(np.float32)
    return r - cv2.GaussianBlur(r, (0, 0), 12)


def shift(a, b):
    """metres the camera moved from a to b (forward positive): the near part of b is searched in a, then the other way round"""
    best = (-1, 0.0)
    n0, n1 = int(.4 / DZ_), int(2.6 / DZ_)
    for s, x, y in ((1, a, b), (-1, b, a)):
        t = y[n0:n1]; m = cv2.matchTemplate(x, t[:, 20:-20], cv2.TM_CCOEFF_NORMED); i = np.unravel_index(int(np.argmax(m)), m.shape)
        if m[i] > best[0]:
            best = (float(m[i]), s * (i[0] - n0) * DZ_)
    return best


def stems(rec):
    s = {os.path.basename(p)[:-4] for d in IMG for p in glob.glob(f'{d}/{rec}_*.jpg')}
    have = lambda x: os.path.exists(f'{RGS}/rail/{x}.png') or os.path.exists(os.path.expanduser(f'~/v26/rgodd/seg/rail/{x}.png'))
    return sorted(x for x in s if have(x))


if __name__ == '__main__':
    out = {}
    for rec in sys.argv[2:]:
        st = stems(rec); g = V[rec]; odo, ncc, last = [0.0], [1.0], above(st[0], g)
        for x in st[1:]:
            c = above(x, g); q, d = shift(last, c)
            odo.append(odo[-1] + (d if q > .25 else (odo[-1] - odo[-2] if len(odo) > 1 else 0.0))); ncc.append(q); last = c
        out[rec] = dict(stems=st, odo=[round(v, 2) for v in odo], ncc=[round(v, 2) for v in ncc]); d = np.diff(odo)
        print(rec, len(st), 'frames, total %.0f m' % odo[-1], 'median ncc %.2f' % np.median(ncc), 'weak (<.25): %d' % sum(v < .25 for v in ncc)); print('  odo every 12th:', [round(v) for v in odo[::12]]); print('  step quantiles', np.percentile(d, [0, 10, 50, 90, 100]).round(2))
    json.dump(out, open(sys.argv[1], 'w'))
