"""Step 2: run one variant.   python run.py --variant v29 [--search full|from_baseline] [--dense] [--warm N] [--jobs 8]
    (default)  the quick search over all sequences + the false-alarm segments -> data/results/<variant>.json
    --dense    every picture of every package as well (the check of the quick search)
    --whole    the same search, but the bursts are cut out of one complete run of every package instead of being warmed up one by one:
               exact, and cheaper than the quick search whenever a picture costs little once the masks are stored (true for v16 and v29)
All bursts are cached under the variant's version (hash of its code and switches), so a second run only reads."""
import argparse, csv, math, random, sys, time
from multiprocessing import Pool

from common import *

VAR = None                                     # the variant of this process
_pk, _msg = {}, {}


def init(name):
    global VAR
    sys.path.insert(0, HERE); VAR = __import__(f'variants.{name}', fromlist=['Variant']).Variant(); VAR.load()


def pkg(name):
    if name not in _pk:
        p = package(name); _pk[name] = p
        if p['ins'].endswith('.json'): ins = load(p['ins'])
        else:
            with open(p['ins'], newline='') as f: ins = [{k: (v if k == 'fix_quality' else int(v) if k == 'time_ms' else float(v)) for k, v in r.items()} for r in csv.DictReader(f)]
        m = [(int(r['time_ms']), 0, r) for r in ins] + ([(int(r['time_ms']), 1, r) for r in load(p['radar'])] if p['radar'] else [])
        _msg[name] = sorted(m, key=lambda x: (x[0], x[1]))
    return _pk[name]


def play(name, first, n, warm):
    """`n` pictures from `first` on, after `warm` pictures of warm-up; ALL radar and INS messages since the start are fed. -> [(rows, ms)]"""
    from variants.base import read
    pk = pkg(name); msg = _msg[name]; VAR.start(pk); out, k = [], 0
    for i in range(max(0, first - warm), first + n):
        fr = pk['frames'][i]
        while k < len(msg) and msg[k][0] <= fr['t']:
            (VAR.on_radar if msg[k][1] else VAR.on_ins)(msg[k][2]); k += 1
        t = time.perf_counter(); f = read(fr, getattr(VAR, 'needs_image', False)); t = 1e3 * (time.perf_counter() - t)
        if i < first: VAR.warm(f)
        else: rows, ms = VAR.frame(f); out.append([rows, dict(ms, read=round(t, 2))])
    return out


def burst(name, first, n, warm):
    if warm < 0: return burst(name, 0, len(pkg(name)['frames']), 0)[first:first + n]
    return memo('rows', f'{VAR.version()}/{name}/{first}_{n}_w{warm}', lambda: play(name, first, n, warm))


class Search:
    """one sequence: sample far -> near, two random checks nearer, then halve the gap between the last miss and the first lasting hit"""

    def __init__(self, q, warm, test):
        self.q, self.warm, self.pk = q, warm, pkg(q['package']); self.o = next(x for x in self.pk['objects'] if x['name'] == q['object']); self.test = test; B = CFG['burst']
        self.ok = [i for a, b in q['visible'] for i in range(a, b - B + 2)]                         # a burst never touches a blocked or invisible picture
        self.S = {}                                                                                 # first picture -> (hit, identified)

    def z(self, i, last=True):
        return dist(self.pk, self.o, self.pk['frames'][i + (CFG['burst'] - 1 if last else 0)])      # the distance at which the burst is complete

    def probe(self, i):
        if i not in self.S:
            B = burst(self.q['package'], i, CFG['burst'], self.warm); z = [dist(self.pk, self.o, self.pk['frames'][i + k]) for k in range(len(B))]
            self.S[i] = [of4([f(self.o, a, r) for a, (r, _) in zip(z, B)]) for f in (hit, identified)]
        return self.S[i][self.test]

    def at(self, z):
        return min(self.ok, key=lambda i: abs(self.z(i) - z))

    def ladder(self, z0, z1):
        """pictures from z0 (far) to z1 (near), each step at least 20 % more pixels, at most 8"""
        n = min(CFG['max_samples'], max(2, 1 + int(math.log(z0 / z1) / math.log(CFG['step']))))
        return sorted({self.at(z0 * (z1 / z0) ** (k / (n - 1))) for k in range(n)})

    def edge(self):
        """(last miss, first picture from which every sampled picture hits); None = there is none"""
        h = None
        for i in sorted(self.S, reverse=True):
            if not self.S[i][self.test]: return i, h
            h = i
        return None, h

    def run(self, start=None):
        far, near = self.z(self.ok[0]), self.z(self.ok[-1])
        if start:                                       # a new variant: the baseline's own pictures from its distance outwards, the two random ones and one more check nearer
            B, h = [x[0] for x in start['samples']], start['hit_frame']
            todo = [i for i in B if h is None or i <= h] + start['guards'] + [i for i in B if h is not None and i > h][:1]
            for i in todo: self.probe(i)
            if h is not None and (self.edge()[1] is None or self.edge()[1] > h): [self.probe(i) for i in B]            # worse than the baseline: look at all its nearer pictures too
        else:
            for i in self.ladder(far, near): self.probe(i)
        rnd = random.Random(f"{CFG['seed']}{self.q['id']}"); guards = []
        for phase in range(3):                          # the checks can move the edge; then the gap is halved again
            m, h = self.edge()
            if h is None: break
            if phase == 0 and not start:
                c = [i for i in self.ok if i > h and i not in self.S]; guards = rnd.sample(c, min(CFG['guards'], len(c)))
                for i in guards: self.probe(i)
            for _ in range(CFG['bisect']):
                m, h = self.edge()
                if h is None or m is None: break
                c = [i for i in self.ok if m < i < h]
                if not c: break
                self.probe(c[len(c) // 2])
            if self.edge() == (m, h): break
        m, h = self.edge()
        return dict(far=far, near=near, miss_m=None if m is None else round(self.z(m), 1), hit_m=None if h is None else round(self.z(h), 1), hit_frame=h, miss_frame=m, guards=guards,
                    samples=[[i, round(self.z(i), 1), int(self.S[i][self.test])] for i in sorted(self.S)])


def one(a):
    q, warm, start = a; t = time.time(); r = {}
    for k, name in enumerate(('detect', 'identify')):
        s = Search(q, warm, k); s.S = r.get('S', {}); r['S'] = s.S; r[name] = s.run((start or {}).get(name))
    r['bursts'] = {i: burst(q['package'], i, CFG['burst'], warm) for i in r['S']}; r.pop('S'); return dict(r, id=q['id'], seconds=round(time.time() - t, 1))


def seg(a):
    g, warm = a; return dict(g, rows=burst(g['package'], g['frames'][0], g['frames'][1] - g['frames'][0] + 1, warm))


def dense(name):
    n = len(pkg(name)['frames']); return name, burst(name, 0, n, 0)


def go(variant, warm, search='full', jobs=8, dens=False):
    S = subset(); out = {}; start = {}
    if search == 'from_baseline':
        start = {r['id']: {k: r[k] for k in ('detect', 'identify')} for r in load(f"{DATA}/results/{CFG['baseline']}.json")['sequences']}
    t = time.time()
    with Pool(jobs, init, (variant,)) as p:
        if warm < 0: p.map(dense, sorted({x['package'] for x in S['sequences'] + S['segments']}), chunksize=1)
        ver = p.apply(version); sq = p.map_async(one, [(q, warm, start.get(q['id'])) for q in sorted(S['sequences'], key=lambda q: -q['visible'][-1][1])], chunksize=1); sg = p.map_async(seg, [(g, warm) for g in S['segments']], chunksize=1)
        out = dict(variant=variant, version=ver, warm=warm, search=search, sequences=sorted(sq.get(), key=lambda r: [q['id'] for q in S['sequences']].index(r['id'])), segments=sg.get(), seconds=0); out['seconds'] = round(time.time() - t, 1)
        if dens:
            t = time.time(); out['dense'] = dict(p.imap_unordered(dense, sorted({q['package'] for q in S['sequences']}), chunksize=1)); out['dense_seconds'] = round(time.time() - t, 1)
    return out


def version():
    return VAR.version()


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--variant', required=True); ap.add_argument('--warm', type=int, default=CFG['warm']); ap.add_argument('--search', default='full'); ap.add_argument('--jobs', type=int, default=8); ap.add_argument('--dense', action='store_true'); ap.add_argument('--whole', action='store_true'); ap.add_argument('--out'); a = ap.parse_args()
    sys.path.insert(0, HERE); r = go(a.variant, -1 if a.whole else a.warm, a.search, a.jobs, a.dense); save(a.out or f'{DATA}/results/{a.variant}.json', r); print(f"{a.variant} {r['version']}: {len(r['sequences'])} sequences in {r['seconds']} s" + (f", all pictures in {r['dense_seconds']} s" if a.dense else ''))
    for q in r['sequences']:
        print(f"{q['id']:20s}", *(f"{k} {q[k]['miss_m']} .. {q[k]['hit_m']}" for k in ('detect', 'identify')), ''.join(str(s[2]) for s in q['detect']['samples']))
