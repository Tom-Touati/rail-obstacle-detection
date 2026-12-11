"""How many pictures of warm-up does a burst need?   python warmup.py --variant v29
Same bursts with 0, 5, 10 ... pictures before them, compared with the run over every picture. Places: the coarse ladder of every sequence
plus 8 places around the point where the complete run starts to detect, where a difference matters most. -> data/results/warmup_<variant>.json"""
import run as R
from run import *

WARM = [0, 5, 10, 15, 20, 30, 40, 60, 80, 120]


def flags(q, o, pk, i, B):
    z = [dist(pk, o, pk['frames'][i + k]) for k in range(len(B))]; return [of4([f(o, a, r[0]) for a, r in zip(z, B)]) for f in (hit, identified)]


def places(q, D):
    s = Search(q, 0, 0); ok, o, pk = s.ok, s.o, s.pk; at = set(s.ladder(s.z(ok[0]), s.z(ok[-1]))); e = lasting([hit(o, dist(pk, o, pk['frames'][i]), D[i][0]) for i in ok])
    if e is not None: at |= {ok[min(len(ok) - 1, max(0, e + d))] for d in (-40, -20, -10, -4, 4, 10, 20, 40)}
    return sorted(at)


def lasting(ok, share=.9):
    """first picture from which at least 90 % of the remaining ones are right (rule of runs/night/validate_all.py)"""
    n, c, b = len(ok), 0, None
    for i in range(n - 1, -1, -1):
        c += ok[i]
        if ok[i] and c / (n - i) >= share: b = i
    return b


def one_w(a):
    q, w = a; name = q['package']; pk = pkg(name); D = burst(name, 0, len(pk['frames']), 0); o = next(x for x in pk['objects'] if x['name'] == q['object']); out = []
    for i in places(q, D):
        out.append([i, flags(q, o, pk, i, burst(name, i, CFG['burst'], w)), flags(q, o, pk, i, D[i:i + CFG['burst']])])
    return q['id'], w, out


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--variant', required=True); ap.add_argument('--jobs', type=int, default=8); a = ap.parse_args(); Q = subset()['sequences']; t = time.time()
    with Pool(a.jobs, init, (a.variant,)) as p: res = p.map(one_w, [(q, w) for w in reversed(WARM) for q in Q], chunksize=1)
    tab = {}
    print('pictures of warm-up | bursts that agree with the complete run: detected, right class | missed though the complete run has it | the other way | sequences with any difference')
    for w in WARM:
        x = [(s, b) for s, v, r in res if v == w for b in r]; n = len(x); d = [b[1][0] == b[2][0] for _, b in x]; e = [b[1][1] == b[2][1] for _, b in x]; bad = sorted({s for s, b in x if b[1][0] != b[2][0]})
        tab[w] = dict(n=n, detect=sum(d), identify=sum(e), under=sum(b[2][0] and not b[1][0] for _, b in x), over=sum(b[1][0] and not b[2][0] for _, b in x), differ=bad); print(f"{w:4d} | {100 * sum(d) / n:5.1f} % {100 * sum(e) / n:5.1f} % of {n} | {tab[w]['under']} | {tab[w]['over']} | {len(bad)} {bad[:7]}")
    save(f'{DATA}/results/warmup_{a.variant}.json', dict(table=tab, detail=res)); print(round(time.time() - t), 's')
