"""N10 second step, numbers of eval/out/n10b_plan.md.   python eval/n10/score_b.py fresh <dir> | scenes <base dir> [ride]"""
import glob, os, pickle, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import replay as Q  # noqa: E402
N = 'CARRY,WIDTH,OWNER'; VER = {'v25': ('PLAIN', .3), 'N10': (N, .3), 'v25 + N16': ('PLAIN,ALARM', .5), 'N10 + N16': (N + ',ALARM', .5), 'N10 + N16 + N18': (N + ',ALARM,MAP', .5)}


def one(R, X, tid, s, th):
    q = [(s - f['odo'], x.get(tid, (0,))[0]) for f, x in zip(R, X)]; m = [(z, p) for z, p in q if 100 <= z <= 700]; on = [p >= th for _, p in m]; k = Q.steady(on)
    return dict(P=np.mean([p >= th for z, p in m if z >= 200]), steady=np.mean(on[k:]) if k is not None else 0., first=m[k][0] if k is not None else 0., C=sum(a != b for a, b in zip(on, on[1:])), caution=np.mean([p >= .3 for z, p in m if z >= 200]))


mean = lambda L, k: np.mean([x[k] for x in L])
if sys.argv[1] == 'fresh':
    D = {os.path.basename(f)[:-4]: pickle.load(open(f, 'rb')) for f in sorted(glob.glob(sys.argv[2] + '/*.pkl'))}; PS = dict(B={90: 650., 91: 780.}, J={90: 820.}); names = {650.: 'B P3', 780.: 'B P4', 820.: 'J child'}
    print('| version | map | P: alarm 200-700 m % | without / with another echo | per person (' + ', '.join(names.values()) + ') | steadiness to 100 m % | first steady m | changes per approach | F: false-alarm s of the empty echoes: in front / behind, of s | caution or more 200-700 m % |\n|' + '---|' * 10)
    for v, (sw, th) in VER.items():
        for mp in ('none', 'at the persons', 'at the empty echo'):
            T, F, tot = [], dict(front=0., behind=0.), 0.
            for n, R in D.items():
                P = PS[n[5]]; pl = [float(x) for x in n.split('@')[1].split('+')]; e = pl[len(P)] if len(pl) > len(P) else None
                if mp == 'at the empty echo' and e is None: continue
                Q.TH = th; X = Q.replay(R, dict(switches=sw, mapped=[] if mp == 'none' else list(P.values()) if mp == 'at the persons' else [e])); T += [dict(one(R, X, t, s, th), s=s, other=e is not None) for t, s in P.items()]
                if e is not None: a, b, _ = Q.false_frames(R, X, 90 + len(P), e); F['front' if min(P.values(), key=lambda s: abs(s - e)) > e else 'behind'] += a; tot += b
            g = lambda c: 100 * np.mean([x['P'] for x in T if c(x)] or [np.nan]); per = ' / '.join(f"{g(lambda x: x['s'] == s):.0f}" for s in names); allp = np.mean([np.mean([x['P'] for x in T if x['s'] == s]) for s in names])
            print(f"| {v} | {mp} | {100 * allp:.1f} | {g(lambda x: not x['other']):.0f} / {g(lambda x: x['other']):.0f} | {per} | {100 * mean(T, 'steady'):.0f} | {mean(T, 'first'):.0f} | {mean(T, 'C'):.1f} | {sum(F.values()):.1f}: {F['front']:.1f} / {F['behind']:.1f} of {tot:.0f} | {100 * mean(T, 'caution'):.0f} |")
else:
    D = {f: pickle.load(open(f, 'rb')) for f in sorted(glob.glob(sys.argv[2] + '/scen*.pkl'))}
    print('| version | map penalty | persons: alarm 200-700 m % | steadiness % | first steady m | changes | other obstacles: alarm 200-700 m % | false-alarm s: shared body / empty track / echo in front of a person |\n|' + '---|' * 8)
    for v, (sw, th) in VER.items():
        for mp in ('as the map is', 'no map', 'at the persons'):
            T, O, F = [], [], {'labelled': 0., 'empty track': 0., 'front': 0.}
            for f, R in D.items():
                n = os.path.basename(f)[:-4]; sc = n[4]; virt = '@' in n; P = {**Q.PERSON.get(sc, {})}; cfg = dict(switches=sw); Q.TH = th
                if sc in 'BJ' or mp == 'at the persons' and (virt or not P): continue
                if mp != 'as the map is': cfg['mapped'] = [] if mp == 'no map' else list(P.values())
                X = Q.replay(R, cfg)
                if not virt: T += [one(R, X, t, s, th) for t, s in P.items()]; O += [one(R, X, t, s, th) for t, s in Q.OTHER.get(sc, {}).items()]
                for t, s in (list(enumerate(map(float, n.split('@')[1].split('+')), 90)) if virt else Q.FALSE.get(sc, {}).items()): F['front' if virt and sc in 'AF' else 'empty track' if virt else 'labelled'] += Q.false_frames(R, X, t, s)[0]
            print(f"| {v} | {mp} | {100 * mean(T, 'P'):.1f} | {100 * mean(T, 'steady'):.0f} | {mean(T, 'first'):.0f} | {mean(T, 'C'):.1f} | {100 * mean(O, 'P'):.1f} | " + ('-' if mp == 'at the persons' else ' / '.join(f'{x:.0f}' for x in F.values())) + ' |')
