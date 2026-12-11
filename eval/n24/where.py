"""where do the strong clear places of the untouched ride lie, and the result with the clear range written in PLAN.md (195-430 and 800-915 m)"""
import sys
from final import *
F = json.load(open(os.path.dirname(os.path.abspath(__file__)) + '/frozen.json'))['ride']; P = {(k.split('|')[0], int(k.split('|')[1])): [np.array(q) for q in v] for k, v in F['scale'].items()}
G, S, T, K, o = get('t1', 'rideall'); D = {n: get('t1', n) for n in PASTE}
for i, u in enumerate((2, 1, 0)):
    v = total0(K, P, u); ok = zones(G, S, T, True)[0]; plan = ok & (S < 915); L = F['line'][i]
    print(u, 'clear places over the frozen line', [(int(s), round(float(x), 1)) for s, x in zip(S[ok], v[ok]) if x > L])
    for a, b, q in ((785, 832, 'switch 785-832 (loose rail end at 824)'), (970, 1075, 'switch 970-1075'), (1078, 1096, 'shadow across the track 1078-1096')): s_ = (S > a) & (S < b) & np.isfinite(v); print('      ', q, 'strongest %.2f at %d m' % (v[s_].max(), S[s_][np.argmax(v[s_])]) if s_.any() else 'not seen')
    for lab, m in (('hindsight: plan range without the switch', plan & (S > 835)| (ok & (S < 435))), ('frozen code', ok), ('range in the plan', plan)):
        c = wmax(v, S, 5., m); t = np.percentile(c, 99); y = {}
        for n in PASTE:
            V = total0(D[n][3], P, u)
            for q, (p, la, h) in D[n][2].items(): k = abs(D[n][1] - p) <= 5; y[q] = (np.nanmax(V[k]) if np.isfinite(V[k]).any() else np.nan)
        kinds = {k: '%d/%d' % (sum(a > t for q, a in y.items() if q.startswith(k)), sum(q.startswith(k) for q in y)) for k in ('block', 'rock', 'branch', 'tripod')}
        print('   %-18s n %d (%d independent) 1 %% line %.2f max %.2f | found %d of %d %s | frozen line %.2f: %d of 16, passes %.1f %% of clear places' % (lab, len(c), len(c) // 10, t, c.max(), sum(a > t for a in y.values()), len(y), kinds, L, sum(a > L for a in y.values()), 100 * (c > L).mean()))
