"""First table (all options of PREREG.md): python run_table.py n2_set.pkl feats_dir out.json out.md"""
import json, sys, time
import numpy as np
import score as S
T0 = time.time(); D = S.Data(sys.argv[1], sys.argv[2]); tr = (D.split == 'train') & D.up; dv = (D.split == 'dev') & D.now & D.up; ck = (D.split == 'check') & D.now & D.up; small = np.isin(D.size, S.SMALL)
wt, wd, wc = D.weights(tr), D.weights(dv & small), D.weights(ck & small); sz = S.size_feat(D); opt = {}; pick = []; lopo = {}


def add(name, z, cost, note=''):
    """z: 5-class scores of all rows; temperature on DEV (all sizes)"""
    w = D.weights(dv); T = S.temper(z[dv], D.y[dv], w[dv]); p = S.softmax(z / T); a = dv & small; opt[name] = dict(p=p, z=z / T, T=T, cost=cost, note=note, dev=S.bacc3(p[a], D.y[a], wd[a])); return opt[name]['dev']


def lr(X, name, cost):
    best = None
    for C in (3e-4, 1e-3, 3e-3, 1e-2, 3e-2, .1, .3):
        f = S.fit_lr(X[tr], D.y[tr], wt[tr], C); z = f(X); a = dv & small; b = S.bacc3(S.softmax(z)[a], D.y[a], wd[a]); pick.append((name, C, round(float(b), 3)))
        if best is None or b > best[0] + 1e-9:
            best = (b, C, z)
    add(name, best[2], cost, f'C={best[1]}'); print(name, round(time.time() - T0), flush=True)
    lo = tr | dv; z = np.full((len(D.y), 5), np.nan)                          # second view: leave one place out over TRAIN + DEV
    for pl in sorted(set(D.place[lo])):
        q = lo & (D.place != pl); z[D.place == pl] = S.fit_lr(X[q], D.y[q], D.weights(q)[q], best[1])(X[D.place == pl])
    lopo[name] = z


v, th = S.v25_scores(D)
def rule(t1, t2):
    q = np.full((len(v), 5), 1e-3); per = v > t1; t = ~per & (th > t2); q[per, 0] = 1; q[t, 1] = q[t, 2] = .5; q[~per & ~t, 4] = 1; return q
a = (dv | (tr & D.now)) & small; w = D.weights(a); gr = np.exp(np.linspace(np.log(1e-4), np.log(.9), 40)); v0, th0 = v, th; M = D.load('m2f')[:, 1:66]
for nm, ids in (('0b person classes, at the place', S.PERSONS), ('0c + animal, rider, bicycle', S.PERSONS + [0, 1, 52, 57]), ('0d + animal, rider, bicycle, sign', S.PERSONS + [0, 1, 52, 57, 46, 49, 50])):      # amendment A1
    v = M[:, ids].sum(1); th = M[:, [i for i in S.THING if i not in ids]].sum(1); best = max(((S.bacc3(rule(x, y)[a], D.y[a], w[a]), x, y) for x in gr for y in gr)); p = rule(best[1], best[2])
    opt[nm] = dict(p=p, z=np.log(p), T=1, cost='m2f', note=f'person > {best[1]:.4f}, thing > {best[2]:.4f}', dev=S.bacc3(p[dv & small], D.y[dv & small], wd[dv & small]), s=v)
v, th = v0, th0; best = max(((S.bacc3(rule(x, y)[a], D.y[a], w[a]), x, y) for x in gr for y in gr)); p = rule(best[1], best[2])
opt['0 v25 scores, two thresholds'] = dict(p=p, z=np.log(p), T=1, cost='m2f', note=f'person > {best[1]:.4f}, thing > {best[2]:.4f} (set on TRAIN + DEV)', dev=S.bacc3(p[dv & small], D.y[dv & small], wd[dv & small]), s=v)
Xs = np.c_[S.seg_feats(D), sz]; lr(Xs, '1 segmenter classes + LR', 'm2f')
for m in ('clip', 'siglip'):
    T = np.load(f'{sys.argv[2]}/{m}_text.npz'); R = []
    for c in ('3.0', '1.8'):
        F = D.load(f'{m}_{c}'); F /= np.linalg.norm(F, axis=1, keepdims=True)
        for k in [q for q in T.files if q not in ('scale', 'bias')]:
            z = F @ T[k].T * float(T['scale']); wdv = D.weights(dv); raw = S.bacc3(S.softmax(z)[dv & small], D.y[dv & small], wd[dv & small]); g = S.bias_fit(z[dv], D.y[dv], wdv[dv]); R.append((S.bacc3(S.softmax(g(z))[dv & small], D.y[dv & small], wd[dv & small]), c, k, g(z), raw)); pick.append((f'2 {m} zero-shot', c, k, round(float(raw), 3), round(float(R[-1][0]), 3)))
    b = max(R, key=lambda r: r[0]); add(f'2 {m} zero-shot', b[3], m, f'context {b[1]}, prompts {b[2]}, 5 offsets fitted on DEV (raw DEV {b[4]:.2f})')
for m in ('dino', 'clip', 'siglip'):
    for c in ('3.0', '1.8', 'both'):
        X = np.concatenate([D.load(f'{m}_{k}') for k in (('3.0', '1.8') if c == 'both' else (c,))], 1)
        if m != 'dino':
            X = X / np.linalg.norm(X, axis=1, keepdims=True)
        lr(np.c_[X, sz], f'3 {m} features {c} + LR', m)
G = np.load(f'{sys.argv[2]}/m2f_groups.npy', mmap_mode='r'); nf = np.where(D.flip == 0)[0]; SH = np.zeros((len(D.y), 16), np.float32); SH[nf] = S.shape(G, D.size[nf]); SH[D.flip == 1] = SH[np.where(D.flip == 1)[0] - 1]; np.save(f'{sys.argv[2]}/shape.npy', SH)
lr(np.c_[Xs, SH, SH * sz], '4 segmenter + shape + LR', 'm2f')
b3 = max((k for k in opt if k[0] == '3'), key=lambda k: opt[k]['dev']); m, c = b3.split()[1], b3.split()[3]; X = np.concatenate([D.load(f'{m}_{k}') for k in (('3.0', '1.8') if c == 'both' else (c,))], 1); lr(np.c_[X, SH, SH * sz, sz], f'4 {m} {c} + shape + LR', f'm2f+{m}')
print(*pick, sep='\n')
L = ['| option | DEV bal. acc. 10-20 px | CHECK bal. acc. 10-20 px [95 %] | minus v25 rule [95 %] | persons found at 5 % false (CHECK) | minus v25 score [95 %] | CHECK calibration error | setting |', '|---|---|---|---|---|---|---|---|']; a = ck & small; base = opt['0 v25 scores, two thresholds']; out = {}
for k, o in opt.items():
    s = o.get('s', np.log(o['p'][:, 0] + 1e-12)); o['s'] = s
    fn = lambda K, w: (S.bacc3(o['p'][K], D.y[K], w), S.bacc3(base['p'][K], D.y[K], w), S.found_at(s[K], D.y[K], w)[0], S.found_at(v[K], D.y[K], w)[0]); B = S.boot(D, a, fn); c = fn(np.where(a)[0], wc[a]); e, _ = S.ece(o['p'][a], D.y[a], wc[a]); lo, hi = S.ci(B); d1, d2 = S.ci(B[:, 0] - B[:, 1]), S.ci(B[:, 2] - B[:, 3])
    L.append(f'| {k} | {S.pc(o["dev"])} | **{S.pc(c[0])}** [{S.pc(lo[0])}-{S.pc(hi[0])}] | {S.pc(c[0] - c[1])} [{S.pc(d1[0])}, {S.pc(d1[1])}] | **{S.pc(c[2])}** [{S.pc(lo[2])}-{S.pc(hi[2])}] | {S.pc(c[2] - c[3])} [{S.pc(d2[0])}, {S.pc(d2[1])}] | {"-" if k[0] == "0" else S.pc(e)} | {o["note"]} |'); out[k] = dict(dev=o['dev'], check=c[0], found=c[2], ece=e, T=o['T'], note=o['note'])
la = ((tr & D.now) | dv) & small; wl = D.weights(la); L += ['', '| leave one place out, TRAIN + DEV, 10-20 px | bal. acc. [95 %] | minus v25 rule (set on the same rows) [95 %] | persons found at 5 % false [95 %] | minus v25 score [95 %] |', '|---|---|---|---|---|']
for k, o in opt.items():
    if k[0] != '0' and k not in lopo:
        continue
    p = S.softmax(lopo[k]) if k in lopo else o['p']; s = np.log(p[:, 0] + 1e-12) if k in lopo else o['s']
    fn = lambda K, w: (S.bacc3(p[K], D.y[K], w), S.bacc3(base['p'][K], D.y[K], w), S.found_at(s[K], D.y[K], w)[0], S.found_at(v[K], D.y[K], w)[0]); B = S.boot(D, la, fn); c = fn(np.where(la)[0], wl[la]); lo_, hi_ = S.ci(B); d1, d2 = S.ci(B[:, 0] - B[:, 1]), S.ci(B[:, 2] - B[:, 3]); out[k].update(lopo=c[0], lopo_found=c[2])
    L.append(f'| {k} | **{S.pc(c[0])}** [{S.pc(lo_[0])}-{S.pc(hi_[0])}] | {S.pc(c[0] - c[1])} [{S.pc(d1[0])}, {S.pc(d1[1])}] | **{S.pc(c[2])}** [{S.pc(lo_[2])}-{S.pc(hi_[2])}] | {S.pc(c[2] - c[3])} [{S.pc(d2[0])}, {S.pc(d2[1])}] |')
open(sys.argv[4], 'w', encoding='utf-8').write('\n'.join(L) + '\n'); json.dump(dict(options=out, picks=pick), open(sys.argv[3], 'w'), indent=1); print('\n'.join(L))
np.savez_compressed(sys.argv[3].replace('.json', '_lopo.npz'), **{k.replace(' ', '_').replace('+', 'a').replace(',', ''): z.astype(np.float32) for k, z in lopo.items()})
np.savez_compressed(sys.argv[3].replace('.json', '_p.npz'), **{k.replace(' ', '_').replace('+', 'a').replace(',', ''): o['p'].astype(np.float32) for k, o in opt.items()})
