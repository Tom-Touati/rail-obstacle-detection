"""N12 tables (CPU). Person score, box, gate and thresholds are v25's (eval/v25_far_score.py).
    python eval/n12/n12_score.py far far_set.pkl maps/far v25maps out_prefix [--extra sil_scores.json]
    python eval/n12/n12_score.py wide n6_set.pkl maps/wide out_prefix"""
import argparse, json, math, os, pickle, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
import v25_far_score as S  # noqa: E402

score = lambda m, w: float(S.boxmean(m, S.HK / w['Z'])[S.gate(w['Z'])].max())
thr = lambda v, q: np.quantile(v, 1 - q, method='higher')


def pairs(h, h0):
    return f'+{int((h & ~h0).sum())} / -{int((~h & h0).sum())}'


def far(a):
    W = pickle.load(open(a.set, 'rb')); sp, kd, bn, src = [np.array([w[k] for w in W]) for k in ('split', 'kind', 'bin', 'src')]; R = {}
    for f in sorted(os.listdir(a.maps)):
        if f != 'index.npy':
            X = np.load(os.path.join(a.maps, f), mmap_mode='r'); R[f[:-4]] = np.array([score(X[i, 0, 0], w) for i, w in enumerate(W)])
    R['e3'] = S.build(W, a.v25, 'e:3', 0)[0]; chk = S.build(W, a.v25, 'b', 0)[0]; print('one against the stored v25 scores: largest difference', float(np.abs(R['one'] - chk).max()))
    if a.extra:
        R.update({k: np.array(v) for k, v in json.load(open(a.extra)).items()})
    L = []; first = [k for k in ('one', 'e3', 'wie1', 'wie5', 'vsrc5', 'vsr5', 'gan') if k in R] + [k for k in R if k.startswith('sil')]
    for s in ('dev', 'check'):
        L += ['', f'### {s.upper()}: persons found at 5 % false alarms on clear windows', '', '| method | ' + ' | '.join(S.BINS) + ' | beyond 250 m | real video persons | pasted persons | against `one`: won / lost | objects taken for a person | clear windows firing at the DEV threshold |', '|' + '---|' * 12]; h0 = None
        for m in first:
            v = R[m]; cl = (sp == s) & (kd == 'clear'); t = thr(v[cl], .05); h = v > t; ps = (sp == s) & (kd == 'person'); fa = ps & (bn > 0); h0 = h if h0 is None else h0; td = thr(v[(sp == 'dev') & (kd == 'clear')], .05); c = lambda q: f'{int(h[q].sum())}/{int(q.sum())}'
            L.append(f'| {m} | ' + ' | '.join(c(ps & (bn == b)) for b in range(5)) + f" | **{c(fa)}** | {c(fa & (src == 'osdar'))} | {c(fa & (src == 'paste'))} | {pairs(h[fa], h0[fa])} | {c((sp == s) & (kd == 'object'))} | {100 * (v[cl] > td).mean():.0f} % |")
    L += ['', "### Report only: the ride's own places at the DEV threshold (hits / windows beyond 250 m)", '', '| method | nearer person | farther person | tripod | empty switch 2 |', '|---|---|---|---|---|']
    for m in first:
        td = thr(R[m][(sp == 'dev') & (kd == 'clear')], .05); L.append(f'| {m} | ' + ' | '.join(f"{int((R[m][(kd == k) & (bn > 0)] > td).sum())}/{int(((kd == k) & (bn > 0)).sum())}" for k in ('person_near', 'person_far', 'tripod', 'turnout_2')) + ' |')
    open(a.out + '.md', 'w', encoding='utf-8').write('\n'.join(L) + '\n'); json.dump({k: [round(float(x), 5) for x in v] for k, v in R.items()}, open(a.out + '_scores.json', 'w')); print('\n'.join(L))


def wide(a):
    W = pickle.load(open(a.set, 'rb')); ix = np.load(os.path.join(a.maps, 'index.npy')); W = [W[i] for i in ix]; sp, kd, src = [np.array([w[k] for w in W]) for k in ('split', 'kind', 'src')]; Z = np.array([w['Z'] for w in W]); ZB = (300, 450, 600, 750); R = {}
    for f in sorted(os.listdir(a.maps)):
        if f != 'index.npy':
            X = np.load(os.path.join(a.maps, f), mmap_mode='r'); R[f[:-4]] = np.array([score(X[i, 0, 0], w) for i, w in enumerate(W)])
    if 'old1' in R:
        Y = [np.load(os.path.join(a.maps, f + '.npy'), mmap_mode='r') for f in ('one', 'old1', 'old2')]; R = {k: v for k, v in R.items() if not k.startswith('old')}; R['e3'] = np.array([score(np.mean([y[i, 0, 0].astype(np.float32) for y in Y], 0), w) for i, w in enumerate(W)])
    L = []
    for s in ('dev', 'check'):
        for q in (.01, .05):
            L += ['', f'### {s.upper()}: real persons found at {100 * q:.0f} % false alarms on {int(((sp == s) & (kd == "clear")).sum())} new clear places', '', '| method | ' + ' | '.join(f'{z} m' for z in ZB) + ' | all | against `one`: won / lost |', '|' + '---|' * 7]; h0 = None
            for m in sorted(R, key=lambda k: (k != 'one', k)):
                v = R[m]; h = v > thr(v[(sp == s) & (kd == 'clear')], q); ps = (sp == s) & (kd == 'person'); h0 = h if h0 is None else h0; c = lambda u: f'{int(h[u].sum())}/{int(u.sum())}'; L.append(f'| {m} | ' + ' | '.join(c(ps & (np.abs(Z - z) < 1)) for z in ZB) + f' | **{c(ps)}** | {pairs(h[ps], h0[ps])} |')
    open(a.out + '.md', 'w', encoding='utf-8').write('\n'.join(L) + '\n'); json.dump({k: [round(float(x), 5) for x in v] for k, v in R.items()}, open(a.out + '_scores.json', 'w')); print('\n'.join(L))


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); sub = ap.add_subparsers(dest='cmd'); p = sub.add_parser('far')
    for k in ('set', 'maps', 'v25', 'out'):
        p.add_argument(k)
    p.add_argument('--extra'); p = sub.add_parser('wide')
    for k in ('set', 'maps', 'out'):
        p.add_argument(k)
    a = ap.parse_args(); {'far': far, 'wide': wide}[a.cmd](a)
