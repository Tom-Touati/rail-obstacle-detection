"""strongest clear places under the final score, as warped pairs. usage: topf.py tag out.png n upto seq..."""
import sys
from final import *; import view as VW
def tops(tag, names, nr, u, which=0):
    F = json.load(open(os.path.dirname(os.path.abspath(__file__)) + '/frozen.json'))['rg' if names[0].startswith('rg') else 'ride']; P = {(k.split('|')[0], int(k.split('|')[1])): [np.array(q) for q in v] for k, v in F['scale'].items()}; L = []
    for n in names:
        G, S, T, K, o = get(tag, n); ride = not n.startswith('rg'); w = 5. if ride else 1.; V = np.array([comb(K, P, b, MODE) for b in range(2, u - 1, -1)]); V[:-1] = np.where(np.isfinite(V[:-1]), V[:-1], 0); V = V.mean(0)[IDX]; v = V.max(0); v[~zones(G, S, T, ride)[which] | ~np.isfinite(v)] = -9
        for _ in range(nr):
            i = int(np.argmax(v))
            if v[i] <= -9: break
            L.append((v[i], n, S[i], int(np.nanargmax(V[:, i])), G, o)); v[abs(S - S[i]) < 2.5 * w] = -9
    return sorted(L, key=lambda q: -q[0])
if __name__ == '__main__':
    R = []; u = int(sys.argv[4])
    for y, n, s, sh, G, o in tops(sys.argv[1], sys.argv[5:], 6, u)[:int(sys.argv[3])]:
        p = C.SHAPES[sh]; print(n, 'S %.1f score %.2f' % (s, y), p[:3])
        for b in range(2, u - 1, -1)[-2:] if False else (u,): R += [VW.tile(G, x, s, p[2], f'{n} S{s:.0f} {y:.1f}', p) for x in VW.pick(o, G, s, b, n=1)]
    cv2.imwrite(sys.argv[2], np.vstack(R))
