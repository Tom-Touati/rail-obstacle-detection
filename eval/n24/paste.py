"""Second test: grey block, rock, branch, tripod pasted on stretches of our ride that were not used for development.
The foot is put on the ballast plane at one reference frame and carried to the other frames by lining up the track bed around it,
so the object stays on the same stones (no rail-top plane, no horizon jumps). Writes only to the scratch folder."""
import sys, json, numpy as np, cv2
from data import *
import core as C
from concurrent.futures import ProcessPoolExecutor as PE
KIND = {'block': ('block', .6), 'rock': ('block', .3), 'branch': ('branch', .6), 'tripod': ('tripod', 1.6)}
PLACES = (226., 322., 412., 860.); K = ('block', 'rock', 'branch', 'tripod'); LAT = (0.15, -0.2, 0.0, 0.25, -0.1)
SETS = {f'T{i}': [(K[(i + j) % 4], PLACES[j], LAT[(i + j) % 5] if K[(i + j) % 4] != 'branch' else 0.) for j in range(4)] for i in range(4)}
ANCH = (38., 55., 80., 115., 165., 230.)


def lib():
    a, sys.argv = sys.argv, ['x']; sys.path.insert(0, 'eval'); import synth_objects as SO; sys.argv = a; return SO.library_ext()


def put(img, cut, u, v, hp):
    """bottom centre on (u, v), hp pixels high, sub-pixel position"""
    h, w = cut.shape[:2]; s = hp / h; c = cut.astype(np.float32); c[..., :3] *= c[..., 3:] / 255
    if s < 1: c = cv2.GaussianBlur(c, (0, 0), .45 / s)
    M = np.float32([[s, 0, u - s * w / 2], [0, s, v - s * h]]); o = cv2.warpAffine(c, M, (img.shape[1], img.shape[0]), flags=cv2.INTER_LINEAR); o = cv2.GaussianBlur(o, (0, 0), .5); a = o[..., 3:] / 255
    return o[..., :3] + (1 - a) * img


def feet(G, S, lat):
    """pixel of the foot in every frame, by lining up the bed"""
    z = S - G.odo; P = {}; fails = 0; n = 0; ref = int(np.argmin(abs(z - 80))); ks = [k for k in range(G.n) if 24 < z[k] < 260]; im = {}
    g = lambda k: im.setdefault(k, G.get(k))
    v = G.view(ref); P[ref] = (float(v['line'](np.array([z[ref]]))[0] + lat * v['f'] / z[ref]), float(v['vh'] + v['F'] / z[ref]))
    def move(a, b, p):
        nonlocal fails, n
        k, j = (a, b) if z[a] < z[b] else (b, a); H0 = G.init(k, j); zz = z[k]; n += 1
        H, q = C.align(g(k), g(j), H0, G.view(k), zz * .72, zz * 1.45, (14, 8))
        if not q['ok']: fails += 1; H = H0
        M = H if a == k else np.linalg.inv(H); u, w = C.ap(M, p[0], p[1]); return float(u), float(w)
    an = [int(np.argmin(abs(z - a))) for a in ANCH if z.min() < a < z.max()]; i = int(np.argmin([abs(k - ref) for k in an])); an[i] = ref
    for d in (range(i + 1, len(an)), range(i - 1, -1, -1)):
        for j in d: P[an[j]] = move(an[j - 1] if j > i else an[j + 1], an[j], P[an[j - 1] if j > i else an[j + 1]])
    for k in ks:
        if k not in P: a = min(an, key=lambda q: abs(np.log(max(z[q], 1) / z[k]))); P[k] = move(a, k, P[a])
    return P, z, fails, n


def one(name):
    G = Ride('rideall'); L = lib(); os.makedirs(f'{SC}/{name}', exist_ok=True); F = []; fl = []
    for kind, S, lat in SETS[name]: P, z, f, n = feet(G, S, lat); F.append((kind, S, lat, P, z)); fl.append((f, n))
    for k in range(G.n):
        if not (G.odo[k] < 388 or 580 < G.odo[k] < 872): continue
        im = cv2.imread(G.path(k)).astype(np.float32)
        for kind, S, lat, P, z in sorted(F, key=lambda q: -q[1]):
            if k in P: c, h = KIND[kind]; im = put(im, L[c]['img'], *P[k], G.P.F_PX * h / z[k])
        cv2.imwrite(f'{SC}/{name}/{G.stems[k]}.jpg', np.clip(im, 0, 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 92])
    json.dump([dict(kind=a, S=b, lat=c, feet={str(k): q for k, q in d.items()}) for a, b, c, d, _ in F], open(f'{SC}/{name}.json', 'w')); return name, fl


if __name__ == '__main__':
    with PE(int(os.environ.get('NP', 4))) as ex:
        for r in ex.map(one, SETS): print(*r, flush=True)
