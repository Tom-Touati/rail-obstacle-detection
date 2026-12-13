"""python sum_ema.py cmp.json [A B]: per package and thing, A (v38i) vs B (v38j) from cmp_stable.py's output.
Real things = labelled with a class other than switch / branch; empty or wrong echoes = 'none' (unlabelled echo tracks, >= 10 rows) and switch / branch."""
import json, sys
D = json.load(open(sys.argv[1], encoding='utf-8')); A, B = (sys.argv[2], sys.argv[3]) if len(sys.argv) > 3 else ('v38i', 'v38j')
EMPTY = ('none', 'switch', 'branch')
worse = []; emp = []; real = []
for p, V in D.items():
    if A not in V or B not in V: print(p, 'missing'); continue
    for key in sorted(set(V[A]) | set(V[B])):
        a = V[A].get(key); b = V[B].get(key); cls = key.split('|')[1].split(':')[-1]
        if a is None or b is None: print(p, key, 'only in', A if b is None else B); continue
        f = lambda r: {q: r[q] for q in ('peak', 's30', 's50', 's68', 'alarm', 'person', 'last68', 'dips')}
        line = dict(pk=p, key=key, a=f(a), b=f(b))
        if cls in EMPTY: emp.append(line)
        else:
            real.append(line)
            def later(x, y): return (x is not None) and (y is None or y < x - 0.5)
            if later(a['alarm'], b['alarm']) or later(a['person'], b['person']): worse.append(line)
print('REAL things (alarm / person / last68 / s50 / dips):')
for l in real:
    a, b = l['a'], l['b']; d = '' if a == b else '  CHANGED'
    print(f"  {l['pk']:14s} {l['key']:34s} {a['alarm']}/{a['person']}/{a['last68']}/{a['s50']}/{a['dips']}  ->  {b['alarm']}/{b['person']}/{b['last68']}/{b['s50']}/{b['dips']}{d}")
print('EMPTY / WRONG echoes (peak, s30 / s50 / s68, dips):')
for l in emp:
    a, b = l['a'], l['b']; d = '' if a == b else '  CHANGED'
    print(f"  {l['pk']:14s} {l['key']:34s} {a['peak']} {a['s30']}/{a['s50']}/{a['s68']} d{a['dips']}  ->  {b['peak']} {b['s30']}/{b['s50']}/{b['s68']} d{b['dips']}{d}")
print('real things losing the alarm or getting person later:', len(worse))
for l in worse: print('  ', l)
