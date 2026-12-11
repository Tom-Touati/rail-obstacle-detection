"""N24 final scoring. 'freeze' reads the development runs and writes frozen.json (scale per shape and band, lines); 'test' applies it once.
usage: final.py freeze <tag>  |  final.py test <tag>"""
import sys, json
from ana4 import *; from ana import MARK
MODE, IDX = 'clip', list(range(7)); DEV_RG, DEV_RIDE = ['rg11', 'rg46', 'rg55'], ['ride']
TEST_RG = ['rg12', 'rg13', 'rg14', 'rg43', 'rg48', 'rg47', 'rg54', 'rg57', 'rg59']; PASTE = ['paste:T0', 'paste:T1', 'paste:T2', 'paste:T3']
TALL = ('bicycle', 'wheelchair', 'stroller at left rail', 'ladder standing', 'gate')             # hide more ground behind them
MARK['57'] = {'gate': (139, 640, 471)}
ALL = [(None, None)]
# switch parts, marked by eye before scoring: (frame, metres ahead) .. (frame, metres ahead), in place coordinates
SWITCH = {'rg11': ALL, 'rg12': ALL, 'rg13': ALL, 'rg14': ALL, 'rg59': ALL, 'rg43': [(None, (66, 10.5))], 'rg46': [(None, (71, 9))], 'rg48': [(None, (48, 10))], 'rg47': [(None, (48, 7))],
          'rg54': [((44, 7), (56, 12)), ((92, 17), None)]}
# recording 57 falls into several stretches, so its switch parts are marked frame by frame: (frame, from m, to m ahead)
SW57 = [(88, 10, 30), (92, 3, 25), (96, 0, 20), (100, 0, 15), (104, 0, 9), (120, 16, 30), (124, 10, 28), (127, 5, 20), (130, 0, 15), (134, 0, 10), (256, 0, 12), (262, 0, 20), (266, 0, 28), (270, 0, 30),
        (288, 14, 30), (292, 6, 30), (296, 0, 28), (300, 0, 28), (306, 0, 28), (310, 4, 28), (314, 10, 28)]


def zones(G, S, T, ride):
    """clear plain track, switch parts"""
    w = 5. if ride else 1.; sw = np.zeros(len(S), bool); ok = np.ones(len(S), bool)
    if ride: sw = (S > 915) & (S < 1100)                         # rail pieces across the track and switch 2
    for a, b in SWITCH.get(G.name, []): sw |= (S >= (-1e9 if a is None else G.odo[a[0]] + a[1])) & (S <= (1e9 if b is None else G.odo[b[0]] + b[1]))
    if G.name == 'rg57':
        for k, a, b in SW57: sw |= (S >= G.odo[k] + a) & (S <= G.odo[k] + b)
    for m, v in T.items():
        if m == 'C_ground' or m in ('turnout_1', 'turnout_2'): continue
        back = (6 * w if ride else 25 if m == 'gate' else 12 if m in TALL else 6); ok &= ~((S > v[0] - 3 * w) & (S < v[0] + back))
    if not ride:
        for k, x in enumerate(G.D['frames']):                    # people walking at the track: neither clear nor an object of this test
            for q in x['B']:
                b = q['box']; z = G.F / max(b[3] - G.vh, 1)
                if z < 28 and abs(((b[0] + b[2]) / 2 - G.view(k)['line'](z)) * z / G.f) < 2: ok &= ~((S > z + G.odo[k] - 2) & (S < z + G.odo[k] + 6))
    return ok & ~sw, ok & sw


def total0(K, P, upto):
    """mean of the bands passed so far; the last band must be there, a missing farther band counts as neutral (0)"""
    v = np.array([comb(K, P, b, MODE) for b in range(2, upto - 1, -1)]); v[:-1] = np.where(np.isfinite(v[:-1]), v[:-1], 0); return v.mean(0)[IDX].max(0)


def get(tag, n, P=None):
    G = seq(n); S = grid(G); T = truth(G); T.pop('_spread', 0); T.update(PLANT.get(n, {})); o = load(tag, n)
    if n.startswith('paste:'):
        J = json.load(open(f'{SC}/{n[6:]}.json')); T = {f"{q['kind']} {q['S']:.0f}": (q['S'], q['lat'], True) for q in J}
    return G, S, T, {k: [stack(o, G, b, S, k) for b in range(3)] for k in ('corr', 'energy', 'flat')}, o


def freeze(tag):
    F = {}
    for dom, names in (('rg', DEV_RG), ('ride', DEV_RIDE)):
        w = 5. if dom == 'ride' else 1.; D = {n: get(tag, n)[:4] for n in names}; Z = {n: zones(D[n][0], D[n][1], D[n][2], dom == 'ride') for n in names}; P = {}
        for kind in ('corr', 'energy', 'flat'):
            for b in range(3): A = np.concatenate([D[n][3][kind][b][:, Z[n][0] | Z[n][1]] for n in names], 1); P[kind, b] = scale(A[:, np.isfinite(A).all(0)])
        F[dom] = dict(scale={f'{k}|{b}': [x.tolist() for x in v] for (k, b), v in P.items()}, line=[])
        for u in (2, 1, 0): c = np.concatenate([wmax(total0(D[n][3], P, u), D[n][1], w, Z[n][0] | Z[n][1]) for n in names]); F[dom]['line'].append(float(np.percentile(c, 99))); print(dom, u, 'line %.2f, places %d (independent about %d)' % (F[dom]['line'][-1], len(c), len(c) * D[names[0]][0].ds / 2 / w))
    json.dump(F, open(os.path.dirname(os.path.abspath(__file__)) + '/frozen.json', 'w'))


def test(tag, names, ride, base=None):
    F = json.load(open(os.path.dirname(os.path.abspath(__file__)) + '/frozen.json'))['ride' if ride else 'rg']; P = {(k.split('|')[0], int(k.split('|')[1])): [np.array(q) for q in v] for k, v in F['scale'].items()}; w = 5. if ride else 1.; D = {n: get(tag, n) for n in names + ([base] if base else [])}; R = {}
    for i, u in enumerate((2, 1, 0)):
        tt = {n: total0(D[n][3], P, u) for n in D}; Z = {n: zones(D[n][0], D[n][1], D[n][2], ride) for n in D}; src = [base] if base else names
        c = np.concatenate([wmax(tt[n], D[n][1], w, Z[n][0]) for n in src]); sw = np.concatenate([wmax(tt[n], D[n][1], w, Z[n][1]) for n in src]); t = np.percentile(c, 99); L = F['line'][i]; G0 = D[src[0]][0]
        print('\n=== from far to %s m: 1 %% line on these clear places %.2f (n %d, about %d independent), frozen line %.2f passes %.1f %% of them; switch places over the 1 %% line %.1f %%, over the frozen line %.1f %% (n %d)' % (G0.bands[u][0], t, len(c), len(c) * G0.ds / 2 / w, L, 100 * (c > L).mean(), 100 * (sw > t).mean(), 100 * (sw > L).mean(), len(sw)))
        for n in D:
            G, S, T, K, o = D[n]; v = tt[n]
            for q, (p, la, h) in T.items():
                if n == 'ride' or (n.startswith('scen') and q in REP + ('C_ground',)): continue
                k = abs(S - p) <= w; k3 = (abs(S - p) <= 3 * w) & np.isfinite(v)
                if not np.isfinite(v[k]).any(): print('   %-9s %-22s NOT SCORED' % (n, q)); R[n, q, u] = None; continue
                y = float(np.nanmax(v[k])); e = float(S[k3][np.argmax(v[k3])] - p); near = float((S[k3][v[k3] > t].min() - p) if (v[k3] > t).any() else np.nan); R[n, q, u] = (y, y > t, y > L, e)
                print('   %-9s %-22s score %.2f  %s %s  strongest place %+.1f m, first place over the line %+.1f m, lateral %.1f' % (n, q, y, 'FOUND' if y > t else 'missed', '(frozen line: %s)' % ('found' if y > L else 'missed'), e, near, la))
    return R, D


def lineup(tag, names):
    for n in names:
        G = seq(n); o = load(tag, n); print(n, 'lined up', ', '.join('%d-%d m %d of %d' % (*G.bands[b], sum(x['q']['ok'] for x in o if x['b'] == b), sum(x['b'] == b for x in o)) for b in range(3)))


if __name__ == '__main__':
    if sys.argv[1] == 'freeze': freeze(sys.argv[2])
    elif sys.argv[1] == 'dev': test(sys.argv[2], DEV_RG, False); test(sys.argv[2], ['scenC', 'scenI', 'scenF', 'scenH'], True, 'ride')
    elif sys.argv[1] == 'rg': lineup(sys.argv[2], TEST_RG); test(sys.argv[2], TEST_RG, False)
    elif sys.argv[1] == 'paste': lineup(sys.argv[2], PASTE + ['rideall']); test(sys.argv[2], PASTE, True, 'rideall')
