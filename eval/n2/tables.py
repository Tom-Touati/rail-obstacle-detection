"""Per-size tables of the chosen option: python tables.py n2_set.pkl feats_dir table.json "<option>" out.md   (CHECK unless stated)"""
import json, re, sys
import numpy as np
import score as S
D = S.Data(sys.argv[1], sys.argv[2]); key = lambda k: re.sub(r'\W+', '_', k); Q = np.load(sys.argv[3].replace('.json', '_p.npz')); p = Q[key(sys.argv[4])]; b = Q[key('0 v25 score')]; v = S.v25_scores(D)[0]
ck = (D.split == 'check') & D.now & D.up & ~D.pasted; L = [f'Option: {sys.argv[4]}. CHECK recordings only. Every physical object has the same weight; brackets: 95 % intervals from a bootstrap over objects and recordings.', '']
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
small = np.isin(D.size, S.SMALL); two = p[:, 0] / (p[:, 0] + (p[:, 1] + p[:, 2]) / 2); TV = .002944884356111288
def auc(s, K, q):
    a, c = K[D.y[K] == 0], K[np.isin(D.y[K], (1, 2))]; qa, qc = q[D.y[K] == 0], q[np.isin(D.y[K], (1, 2))]; return ((s[a][:, None] > s[c][None]) + .5 * (s[a][:, None] == s[c][None])).dot(qc).dot(qa) / qa.sum() / qc.sum()
def found2(s, K, q, f=.05):
    c = np.isin(D.y[K], (1, 2)); o = np.argsort(-s[K][c], kind='stable'); u = np.cumsum(q[c][o]) / q[c].sum(); t = s[K][c][o][min(np.searchsorted(u, f, side='right'), c.sum() - 1)]; a = D.y[K] == 0; return np.average(s[K][a] > t, weights=q[a])
L += ['', '### Person or object? (only crops with something there: the planned use)', '', '| size px | chance that a person scores above an object: identity | v25 score | difference | persons found when 5 % of the objects pass: identity | v25 score | difference |', '|---|---|---|---|---|---|---|']
for nm, q0 in [(str(s), D.size == s) for s in S.SIZES] + [('10-20', small), ('10-20, objects pasted ON the track', small)]:
    m = ck & q0 & (Y < 2) & (Y >= 0) if 'pasted' not in nm else (D.split == 'check') & D.now & D.up & q0 & ((D.y == 0) | D.pasted)
    fn = lambda K, q: (auc(two, K, q), auc(v, K, q), found2(two, K, q), found2(v, K, q)); w = D.weights(m); c = fn(np.where(m)[0], w[m]); B = S.boot(D, m, fn, 400); lo, hi = S.ci(B); d1, d2 = S.ci(B[:, 0] - B[:, 1]), S.ci(B[:, 2] - B[:, 3]); f = lambda i: f'{S.pc(c[i])} [{S.pc(lo[i])}-{S.pc(hi[i])}]'
    L.append(f'| {nm} | **{f(0)}** | {f(1)} | {S.pc(c[0] - c[1])} [{S.pc(d1[0])}, {S.pc(d1[1])}] | **{f(2)}** | {f(3)} | {S.pc(c[2] - c[3])} [{S.pc(d2[0])}, {S.pc(d2[1])}] |')
L += ['', '### Who is called a person at the working settings, 10-20 px (%)', '', '| | persons | poles | low objects | vehicles | nothing, track | nothing, beside | pasted objects on the track |', '|---|---|---|---|---|---|---|---|']
G = [ck & (D.y == 0), ck & (D.y == 1), ck & (D.y == 2), ck & (D.y == 3), ck & (D.tag == 'track'), ck & (D.tag == 'beside'), (D.split == 'check') & D.now & D.pasted]
for nm, h in (("v25's own threshold", v > TV), ('v25 with the threshold of the table', v > .0053), ('identity: person is the likeliest of three', P3.argmax(1) == 0), ('identity: person likelier than object', two > .5), ('identity: person likelier than object, vehicle counted as object', p[:, 0] > p[:, 1:4].sum(1) / 3)):
    L.append(f'| {nm} | ' + ' | '.join(S.pc(h[g & small].mean()) for g in G) + ' |')
L += ['', '### Five classes, 10-20 px (a look only: few objects per class)', '', '| true class | ' + ' | '.join(S.CL) + ' | physical objects |', '|---|' + '---|' * 6]
for k in range(5):
    m = ck & np.isin(D.size, S.SMALL) & (D.y == k); w = D.weights(m); h = p[m].argmax(1); L.append(f'| {S.CL[k]} | ' + ' | '.join(S.pc(np.average(h == j, weights=w[m])) for j in range(5)) + f' | {len(set(D.obj[m]))} |')
L += ['', '### Calibration: is "80 % sure" right 80 % of the time?', '', '| how sure | crops | mean stated | right |', '|---|---|---|---|']
for nm, m in (('45-30 px', ck & (D.size >= 30)), ('20-10 px', ck & (D.size <= 20))):
    m = m & (Y >= 0); w = D.weights(m)[m]; e, R = S.ece(P3[m], Y[m], w, (.33, .5, .6, .7, .8, .9, 1.001)); L += [f'| {nm}: {100 * a:.0f}-{100 * c:.0f} % | {n} | {S.pc(x)} | {S.pc(y)} |' for a, c, n, x, y, _ in R] + [f'| {nm}: mean gap | {int(m.sum())} | | {S.pc(e)} points |']
L += ['', '### Log-odds person against object (equal priors), 10-20 px', '', '| crop | 10th | median | 90th percentile |', '|---|---|---|---|']
lo = np.log(P3[:, 0] + 1e-9) - np.log(P3[:, 1] + 1e-9)
for k in range(3):
    m = ck & np.isin(D.size, S.SMALL) & (Y == k); L.append(f'| {N3[k]} | ' + ' | '.join(f'{x:+.1f}' for x in np.percentile(lo[m], [10, 50, 90])) + ' |')
L += ['', '### By source, 10-20 px: share right', '', '| source | person | object | nothing |', '|---|---|---|---|']
for pl in sorted(set(D.place[ck])):
    r = [ck & np.isin(D.size, S.SMALL) & (D.place == pl) & (Y == k) for k in range(3)]; L.append(f'| {pl} | ' + ' | '.join(f'{S.pc((P3[m].argmax(1) == k).mean())} ({int(m.sum())})' if m.any() else '-' for k, m in enumerate(r)) + ' |')
m = (D.split == 'check') & D.now & ~D.up & np.isin(D.size, S.SMALL) & (D.y == 0)
if m.any():
    L += ['', f'Lying persons (report only, {int(m.sum())} crops, {len(set(D.obj[m]))} persons, 10-20 px): answered person {S.pc((P3[m].argmax(1) == 0).mean())} %, object {S.pc((P3[m].argmax(1) == 1).mean())} %, nothing {S.pc((P3[m].argmax(1) == 2).mean())} %.']
m2 = ck & small & (Y < 2) & (Y >= 0); w = D.weights(m2)[m2]; q2 = np.stack([two, 1 - two], 1)[m2]; e, R = S.ece(q2, Y[m2], w, (.5, .6, .7, .8, .9, 1.001)); L += ['', '### Calibration of "person or object", 10-20 px', '', '| how sure | crops | mean stated | right |', '|---|---|---|---|'] + [f'| {100 * a:.0f}-{100 * c:.0f} % | {n} | {S.pc(x)} | {S.pc(y)} |' for a, c, n, x, y, _ in R] + [f'| mean gap | {int(m2.sum())} | | {S.pc(e)} points |']
open(sys.argv[5], 'w', encoding='utf-8').write('\n'.join(L) + '\n'); print('\n'.join(L))
