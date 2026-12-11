"""pictures of warped pairs. tile(G, rec, S) -> newer | older as flat | difference | older as standing | difference"""
import sys, pickle
from data import *
from ana import seq, truth
def crops(G, x, S, lat=0., half=2.2, H=None, colour=False):
    k, j = x['k'], x['j']; v = G.view(k); z = S - G.odo[k]; foot = v['vh'] + v['F'] / z; c = float(v['line'](np.array([z]))[0]) + lat * v['f'] / z; w = half * v['f'] / z
    if colour: a, b = (cv2.imread(G.path(q)).astype(np.float32) for q in (k, j))
    else: a, b = (cv2.GaussianBlur(G.get(q), (0, 0), .6).astype(np.float32) for q in (k, j))
    N = 260; M = 180; X, Y = np.meshgrid((np.arange(N) + .5) / N * 2 * w + c - w, foot + (np.arange(M) - .62 * M) * 2 * w / N)
    r = lambda im, u, q: cv2.remap(im, u.astype(np.float32), q.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    H = x['H'] if H is None else H; A = r(a, X, Y); F = r(b, *C.ap(H, X, Y)); e = .3 * v['f'] / z; xl, yl = C.ap(H, c - e, foot); xr, yr = C.ap(H, c + e, foot); s = np.hypot(xr - xl, yr - yl) / 2 / e; x0, y0 = C.ap(H, c, foot)
    return A, F, r(b, x0 + (X - c) * s, y0 + (Y - foot) * s), (z, N, M, w, foot)
def norm(a, b):
    b = (b - b.mean()) * (a.std() / (b.std() + 1e-3)) + a.mean(); return b
def tile(G, x, S, lat=0., txt='', shp=(1.1, .45)):
    A, F, U, (z, N, M, w, foot) = crops(G, x, S, lat); o = []
    half = 2.2; p0 = None
    for q, t in ((A, 'newer'), (norm(A, F), 'as flat'), (np.clip(128 + 1.5 * (A - norm(A, F)), 0, 255), 'diff flat'), (norm(A, U), 'as standing'), (np.clip(128 + 1.5 * (A - norm(A, U)), 0, 255), 'diff standing')):
        q = cv2.cvtColor(np.clip(q, 0, 255).astype(np.uint8), cv2.COLOR_GRAY2BGR); p = N / (2 * 2.2)
        y = int(.62 * M); cv2.rectangle(q, (int(N / 2 - shp[0] / 2 * p), int(y - shp[1] * p)), (int(N / 2 + shp[0] / 2 * p), y), (0, 200, 255), 1); cv2.putText(q, t, (4, 14), 0, .45, (0, 0, 255), 1, cv2.LINE_AA); o.append(q)
    cv2.putText(o[0], '%s z %.0f d %.1f' % (txt, z, x['d']), (4, M - 6), 0, .42, (0, 255, 255), 1, cv2.LINE_AA); return np.hstack(o)
def pick(o, G, S, b, r=1.3, n=1):
    q = [x for x in o if x['b'] == b and x['sc'] is not None and G.bands[b][0] <= S - G.odo[x['k']] < G.bands[b][1] and x['r'] == r]
    return [q[i] for i in np.linspace(0, len(q) - 1, min(n, len(q))).astype(int)] if q else []
if __name__ == '__main__':
    tag, out = sys.argv[1:3]; R = []
    for a in sys.argv[3:]:            # seq,S or name,lat,band[,n]
        n, s, lat, b, m = a.split(','); G = seq(n); o = pickle.load(open(f"{SC}/{tag}/{n.replace(':', '_')}.pkl", 'rb')); T = truth(G)
        if s in T: S, lat = T[s][0], T[s][1] if lat == 't' else float(lat)
        else: S, lat = float(s), float(lat)
        R += [tile(G, x, S, lat, f'{n} {s[:14]}') for x in pick(o, G, S, int(b), n=int(m))]
    cv2.imwrite(out, np.vstack(R))
