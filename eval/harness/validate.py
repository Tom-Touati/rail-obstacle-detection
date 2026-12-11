"""Step 5: is the quick search right?   python validate.py v29 v16     (needs run.py --dense)
Per sequence: the quick answer, the same search on the complete run (shows what only the warm-up changes), and the answer from all pictures:
'lasting' = from there on at least 90 % of all bursts detect, 'strict' = all of them. Agreement = both find nothing, or the distances differ by at most 10 % or 5 m."""
import run as R
from run import *
from warmup import lasting


class OnDense(Search):
    def probe(self, i):
        if i not in self.S:
            self.S[i] = [of4([f(self.o, dist(self.pk, self.o, self.pk['frames'][i + k]), self.D[i + k][0]) for k in range(CFG['burst'])]) for f in (hit, identified)]
        return self.S[i][self.test]


same = lambda a, b: (a is None) == (b is None) and (a is None or abs(a - b) <= max(5.0, .1 * max(a, b)))
if __name__ == '__main__':
    Q = {q['id']: q for q in subset()['sequences']}; OUT = {}
    for name in sys.argv[1:]:
        v = load(f'{DATA}/results/{name}.json'); n = {k: [0, 0, 0] for k in ('detect', 'identify')}; t = OUT[name] = []
        print(f'\n{name}, {v["warm"]} pictures warm-up\n{"sequence":20s} quick search   | same search, complete run | all pictures: lasting, strict, share of bursts that detect')
        for s in v['sequences']:
            q = Q[s['id']]; D = v['dense'][q['package']]; r = dict(id=s['id'], split=q['split'])
            for k, test in enumerate(n):
                d = OnDense(q, 0, k); d.D = D; x = d.run(); fl = [d.probe(i) for i in d.ok]; b, st = lasting(fl), lasting(fl, 1.0); zz = lambda i: None if i is None else round(d.z(d.ok[i]), 1)
                r[test] = dict(quick=[s[test]['miss_m'], s[test]['hit_m']], on_dense=[x['miss_m'], x['hit_m']], lasting=zz(b), strict=zz(st), share=round(sum(fl) / len(fl), 2)); u = r[test]
                u['ok'] = same(u['quick'][1], u['lasting']); u['ok_strict'] = same(u['quick'][1], u['strict']); u['ok_warm'] = same(u['quick'][1], u['on_dense'][1]); n[test][0] += u['ok']; n[test][1] += u['ok_strict']; n[test][2] += u['ok_warm']
            u = r['detect']; t.append(r); print(f"{s['id']:20s} {str(u['quick']):15s}| {str(u['on_dense']):15s}| {u['lasting']}, {u['strict']}, {u['share']}", '' if u['ok'] else '  <-- differs', '' if u['ok_warm'] else '  (warm-up)', '' if r['identify']['ok'] else f"   right class: {r['identify']}")
        for k, x in n.items(): print(f'{name} {k}: agrees with lasting {x[0]}, with strict {x[1]}, with the same search on the complete run {x[2]} of {len(t)}')
    save(HERE + '/out/validation.json', OUT, indent=0)
