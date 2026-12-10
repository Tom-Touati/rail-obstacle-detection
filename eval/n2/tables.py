"""Per-size tables of the chosen option: python tables.py n2_set.pkl feats_dir table.json "<option>" out.md   (CHECK unless stated)"""
import json, sys
import numpy as np
import score as S
D = S.Data(sys.argv[1], sys.argv[2]); key = lambda k: k.replace(' ', '_').replace('+', 'a').replace(',', ''); Q = np.load(sys.argv[3].replace('.json', '_p.npz')); p = Q[key(sys.argv[4])]; b = Q[key('0 v25 scores, two thresholds')]; v = S.v25_scores(D)[0]
ck = (D.split == 'check') & D.now & D.up; L = [f'Option: {sys.argv[4]}. CHECK recordings only. Every physical object has the same weight; brackets: 95 % intervals from a bootstrap over objects and recordings.', '']
P3 = S.three(p); N3 = ['person', 'object', 'nothing']; Y = S.Y3[D.y]
L += ['### By size: three answers (person / object, not a person / nothing)', '', '| size px | crops (person, object, nothing) | balanced accuracy | v25 rule | persons found at 5 % false | v25 score at 5 % false |', '|---|---|---|---|---|---|']
for s in S.SIZES + ['10-20']:
    m = ck & (np.isin(D.size, S.SMALL) if s == '10-20' else D.size == s); w = D.weights(m); sc = np.log(p[:, 0] + 1e-12)
    fn = lambda K, q: (S.bacc3(p[K], D.y[K], q), S.bacc3(b[K], D.y[K], q), S.found_at(sc[K], D.y[K], q)[0], S.found_at(v[K], D.y[K], q)[0]); c = fn(np.where(m)[0], w[m]); lo, hi = S.ci(S.boot(D, m, fn)); f = lambda i: f'{S.pc(c[i])} [{S.pc(lo[i])}-{S.pc(hi[i])}]'
    L.append(f'| {s} | {", ".join(str(int((m & (Y == k)).sum())) for k in range(3))} | **{f(0)}** | {f(1)} | **{f(2)}** | {f(3)} |')
L += ['', '### Confusion by size: share (%) of each true class that gets each answer', '', '| size px | true class | person | object | nothing | crops | physical objects |', '|---|---|---|---|---|---|---|']
for s in S.SIZES:
    for k in range(3):
        m = ck & (D.size == s) & (Y == k); w = D.weights(m); h = P3[m].argmax(1); L.append(f'| {s} | {N3[k]} | ' + ' | '.join((f'**{S.pc(np.average(h == j, weights=w[m]))}**' if j == k else S.pc(np.average(h == j, weights=w[m]))) for j in range(3)) + f' | {int(m.sum())} | {len(set(D.obj[m]))} |')
L += ['', '### Five classes, 10-20 px (a look only: few objects per class)', '', '| true class | ' + ' | '.join(S.CL) + ' | physical objects |', '|---|' + '---|' * 6]
for k in range(5):
    m = ck & np.isin(D.size, S.SMALL) & (D.y == k); w = D.weights(m); h = p[m].argmax(1); L.append(f'| {S.CL[k]} | ' + ' | '.join(S.pc(np.average(h == j, weights=w[m])) for j in range(5)) + f' | {len(set(D.obj[m]))} |')
L += ['', '### Calibration: is "80 % sure" right 80 % of the time?', '', '| how sure | crops | mean stated | right |', '|---|---|---|---|']
for nm, m in (('45-30 px', ck & (D.size >= 30)), ('20-10 px', ck & (D.size <= 20))):
    m = m & (Y >= 0); w = D.weights(m)[m]; e, R = S.ece(P3[m], Y[m], w, (.33, .5, .6, .7, .8, .9, 1.001)); L += [f'| {nm}: {100 * a:.0f}-{100 * c:.0f} % | {n} | {S.pc(x)} | {S.pc(y)} |' for a, c, n, x, y, _ in R] + [f'| {nm}: mean gap | {int(m.sum())} | | {S.pc(e)} points |']
L += ['', '### Log-odds for a person against everything else (equal priors), 10-20 px', '', '| crop | 10th | median | 90th percentile |', '|---|---|---|---|']
lo = np.log(P3[:, 0] + 1e-9) - np.log((P3[:, 1] + P3[:, 2]) / 2 + 1e-9)
for k in range(3):
    m = ck & np.isin(D.size, S.SMALL) & (Y == k); L.append(f'| {N3[k]} | ' + ' | '.join(f'{x:+.1f}' for x in np.percentile(lo[m], [10, 50, 90])) + ' |')
L += ['', '### By source, 10-20 px: share right', '', '| source | person | object | nothing |', '|---|---|---|---|']
for pl in sorted(set(D.place[ck])):
    r = [ck & np.isin(D.size, S.SMALL) & (D.place == pl) & (Y == k) for k in range(3)]; L.append(f'| {pl} | ' + ' | '.join(f'{S.pc((P3[m].argmax(1) == k).mean())} ({int(m.sum())})' if m.any() else '-' for k, m in enumerate(r)) + ' |')
m = (D.split == 'check') & D.now & ~D.up & np.isin(D.size, S.SMALL) & (D.y == 0)
if m.any():
    L += ['', f'Lying persons (report only, {int(m.sum())} crops, {len(set(D.obj[m]))} persons, 10-20 px): answered person {S.pc((P3[m].argmax(1) == 0).mean())} %, object {S.pc((P3[m].argmax(1) == 1).mean())} %, nothing {S.pc((P3[m].argmax(1) == 2).mean())} %.']
open(sys.argv[5], 'w', encoding='utf-8').write('\n'.join(L) + '\n'); print('\n'.join(L))
