"""Table after amendment A2 (track / beside balanced): python run_table2.py all_meta.pkl feats_all out.json out.md"""
import json, re, sys, time
import numpy as np
import score as S
T0 = time.time(); D = S.Data(sys.argv[1], sys.argv[2]); F = sys.argv[2]; small = np.isin(D.size, S.SMALL); base = D.now & D.up; tr = (D.split == 'train') & D.up; dv = (D.split == 'dev') & base; ck = (D.split == 'check') & base & ~D.pasted; ckp = (D.split == 'check') & base & D.pasted; la = ((tr & D.now) | dv) & small
ron = D.real_on & base & small; sz = S.size_feat(D); opt, pick = {}, []; places = sorted(set(D.place[tr | dv])); rec = np.array([(re.match(r'rg_yard/(1[1-4])/', o) or [0, ''])[1] for o in D.obj]); cutrec = np.array([(re.match(r'paste/(\d\d)_', o) or [0, ''])[1] for o in D.obj]); near = lambda m: D.weights(m)
M = D.load('m2f'); near65 = M[:, 1:66]; v25 = S.v25_scores(D)


def put(name, p, s, note, lp=None, ls=None, lr_=None):
    """p, s: answers and person score of the model trained on TRAIN; lp, ls: leave-one-place-out; lr_: leave-one-yard-recording-out (for the real objects on the track)"""
    a = dv & small; opt[name] = dict(p=p, s=s, note=note, lp=p if lp is None else lp, ls=s if ls is None else ls, lr=p if lr_ is None else lr_, dev=S.bacc3(p[a], D.y[a], D.weights(a)[a]), lopo=S.bacc3((p if lp is None else lp)[la], D.y[la], D.weights(la)[la])); print(name, 'DEV', round(opt[name]['dev'], 3), 'LOPO', round(opt[name]['lopo'], 3), note, round(time.time() - T0), flush=True)


def rules(nm, v, th):
    a = la; w = D.weights(a); gr = np.exp(np.linspace(np.log(1e-4), np.log(.9), 40)); y = D.y[a]; va, ta, wa = v[a], th[a], w[a]
    def rule(v, t, t1, t2):
        q = np.full((len(v), 5), 1e-3); per = v > t1; x = ~per & (t > t2); q[per, 0] = 1; q[x, 1] = q[x, 2] = .5; q[~per & ~x, 4] = 1; return q
    b = max(((S.bacc3(rule(va, ta, i, j), y, wa), i, j) for i in gr for j in gr)); put(nm, rule(v, th, b[1], b[2]), v, f'person > {b[1]:.4f}, thing > {b[2]:.4f}')


rules('0 v25 score', *v25); P_ = S.PERSONS; A_ = P_ + [0, 1, 52, 57]
rules('0b person classes at the place', near65[:, P_].sum(1), near65[:, [i for i in S.THING if i not in P_]].sum(1)); rules('0c + animal, rider, bicycle', near65[:, A_].sum(1), near65[:, [i for i in S.THING if i not in A_]].sum(1))


def lr(X, name, Cs=(1e-4, 3e-4, 1e-3, 3e-3, 1e-2, 3e-2)):
    X = np.c_[X, sz]; best = None; wt = D.weights(tr); a = dv & small; wa = D.weights(a)[a]
    for C in Cs:
        z = S.fit_lr(X[tr], D.y[tr], wt[tr], C)(X); b = S.bacc3(S.softmax(z[a]), D.y[a], wa); pick.append((name, C, round(float(b), 3)))
        if best is None or b > best[0] + 1e-9:
            best = (b, C, z)
    _, C, z = best; w = D.weights(dv); T = S.temper(z[dv], D.y[dv], w[dv]); lo = tr | dv; zl = np.zeros_like(z); zr = np.zeros_like(z)
    for pl in places:
        q = lo & (D.place != pl); zl[D.place == pl] = S.fit_lr(X[q], D.y[q], D.weights(q)[q], C)(X[D.place == pl])
    for r in ('11', '12', '13', '14'):
        q = lo & (rec != r) & (cutrec != r) & ~(D.real_on & (rec == '')); zr[rec == r] = S.fit_lr(X[q], D.y[q], D.weights(q)[q], C)(X[rec == r])
    p = S.softmax(z / T); pl_ = S.softmax(zl / T); put(name, p, np.log(p[:, 0] + 1e-12), f'C={C}, T={T:.2f}', pl_, np.log(pl_[:, 0] + 1e-12), S.softmax(zr / T))


def feat(m, c):
    X = np.concatenate([D.load(f'{m}_{k}') for k in (('3.0', '1.8') if c == 'both' else (c,))], 1); return X if m == 'dino' else X / np.linalg.norm(X, axis=1, keepdims=True)


if __name__ == '__main__':
    lr(S.seg_feats(D), '1 segmenter classes')
    for m in ('clip', 'siglip'):
        T = np.load(f'{F}/{m}_text.npz'); R = []; w = D.weights(dv); a = dv & small; wa = D.weights(a)[a]
        for c in ('3.0', '1.8'):
            for k in [q for q in T.files if q not in ('scale', 'bias')]:
                z = feat(m, c) @ T[k].T * float(T['scale']); g = S.bias_fit(z[dv], D.y[dv], w[dv]); p = S.softmax(g(z)); R.append((S.bacc3(p[a], D.y[a], wa), f'context {c}, prompts {k}, offsets from DEV', p))
        b = max(R, key=lambda r: r[0]); put(f'2 {m} zero-shot', b[2], np.log(b[2][:, 0] + 1e-12), b[1])
    for m in ('dino', 'clip', 'siglip'):
        for c in ('3.0', '1.8', 'both'):
            lr(feat(m, c), f'3 {m} {c}')
    G = np.load(f'{F}/m2f_groups.npy', mmap_mode='r'); nf = np.where(D.flip == 0)[0]; SH = np.zeros((len(D.y), 16), np.float32); SH[nf] = S.shape(G, D.size[nf]); f1 = np.where(D.flip == 1)[0]; SH[f1] = SH[f1 - 1]; lr(np.c_[S.seg_feats(D), SH, SH * sz], '4 segmenter + shape')
    b3 = max((k for k in opt if k[0] == '3'), key=lambda k: opt[k]['dev'] + opt[k]['lopo']); lr(np.c_[feat(*b3.split()[1:]), SH, SH * sz], f'4 {b3[2:]} + shape')
    for i in range(0, len(pick), 6):
        print(pick[i][0], [q[1:] for q in pick[i:i + 6]])


def report(jf, mf):
    b0 = opt['0 v25 score']; a = ck & small; wc = D.weights(a); wl = D.weights(la); out = {}; N = lambda p, m: 1 - (S.three(p[m]).argmax(1) == 2).mean(); R = lambda p, m: (S.three(p[m]).argmax(1) == 1).mean()
    L = ['Balanced accuracy of three answers (person / object, not a person / nothing), crops of 10, 14 and 20 px. "Nothing" = half on the track, half beside it. Brackets: 95 % intervals (bootstrap over objects and recordings).', '', '| option | DEV | leave one place out (TRAIN + DEV) | CHECK | CHECK minus v25 [95 %] | CHECK persons found at 5 % false | minus v25 [95 %] | real objects ON the track not called "nothing" | pasted objects ON the track, CHECK, not called "nothing" | setting |', '|---|---|---|---|---|---|---|---|---|---|']
    for k, o in opt.items():
        fn = lambda K, w: (S.bacc3(o['p'][K], D.y[K], w), S.bacc3(b0['p'][K], D.y[K], w), S.found_at(o['s'][K], D.y[K], w)[0], S.found_at(b0['s'][K], D.y[K], w)[0]); B = S.boot(D, a, fn, 400); c = fn(np.where(a)[0], wc[a]); lo, hi = S.ci(B); d1, d2 = S.ci(B[:, 0] - B[:, 1]), S.ci(B[:, 2] - B[:, 3]); f2 = lambda K, w: (S.bacc3(o['lp'][K], D.y[K], w),); ll, lh = S.ci(S.boot(D, la, f2, 300)); pc = S.pc
        s1, s2 = N(o['lr'], ron), N(o['p'], ckp & small); out[k] = dict(dev=o['dev'], lopo=o['lopo'], check=c[0], found=c[2], real_on=s1, pasted_on=s2, note=o['note'])
        L.append(f'| {k} | {pc(o["dev"])} | {pc(o["lopo"])} [{pc(ll[0])}-{pc(lh[0])}] | **{pc(c[0])}** [{pc(lo[0])}-{pc(hi[0])}] | {pc(c[0] - c[1])} [{pc(d1[0])}, {pc(d1[1])}] | **{pc(c[2])}** [{pc(lo[2])}-{pc(hi[2])}] | {pc(c[2] - c[3])} [{pc(d2[0])}, {pc(d2[1])}] | {pc(s1)} (right: {pc(R(o["lr"], ron))}) | {pc(s2)} (right: {pc(R(o["p"], ckp & small))}) | {o["note"]} |')
    L += ['', f'Crops: CHECK {int(a.sum())} (persons {int((a & (D.y == 0)).sum())}, objects {int((a & np.isin(D.y, (1, 2))).sum())}, nothing {int((a & (D.y == 4)).sum())}); real objects on the track {int(ron.sum())} crops of 7 objects, each judged by a model that never saw its recording; pasted {int((ckp & small).sum())} crops of 7 cut-outs.']
    open(mf, 'w', encoding='utf-8').write('\n'.join(L) + '\n'); json.dump(dict(options=out, picks=pick), open(jf, 'w'), indent=1); print('\n'.join(L)); key = lambda k: re.sub(r'\W+', '_', k)
    np.savez_compressed(jf.replace('.json', '_p.npz'), **{key(k): o['p'].astype(np.float32) for k, o in opt.items()}); np.savez_compressed(jf.replace('.json', '_lopo.npz'), **{key(k): o['lp'].astype(np.float32) for k, o in opt.items()}); np.savez_compressed(jf.replace('.json', '_loro.npz'), **{key(k): o['lr'].astype(np.float32) for k, o in opt.items()})


if __name__ == '__main__':
    report(*sys.argv[3:5])
