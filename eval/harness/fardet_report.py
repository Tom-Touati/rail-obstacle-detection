"""fardet: tables and figure from fardet.py's fardet.json (+ its crops folder).  python fardet_report.py RUN_DIR OUT.md OUT.png
AUC = Mann-Whitney (ties 1/2); TPR at 5 % FPR: threshold = the 95th percentile of the EMPTY-track negatives' scores in the same band (higher score
= more 'object'); nothing else is set from these crops. Never reads evaluate.py."""
import json, os, sys

import numpy as np

M = ['dtxt', 'knn', 'm2f', 'owl', 'hole']
NAME = dict(dtxt='dino.txt prompts', knn='DINOv3 k-NN (LORO store)', m2f='Mapillary thing px', owl='OWLv2 detector', hole='rail hole (Mapillary rail)')
BANDS = ['0-150', '150-300', '300-500', '500-700']


def auc(p, n):
    p, n = np.asarray(p, float), np.asarray(n, float)
    if len(p) == 0 or len(n) == 0: return None
    r = np.concatenate([p, n]); order = r.argsort(kind='mergesort'); ranks = np.empty(len(r)); ranks[order] = np.arange(1, len(r) + 1)
    for v in np.unique(r):                                                            # average ranks on ties
        k = r == v
        if k.sum() > 1: ranks[k] = ranks[k].mean()
    return float((ranks[:len(p)].sum() - len(p) * (len(p) + 1) / 2) / (len(p) * len(n)))


def tpr5(p, e):
    if len(p) == 0 or len(e) < 5: return None
    t = np.quantile(e, 0.95); return float(np.mean(np.asarray(p) > t))


def f(x): return '-' if x is None else f'{x:.2f}'


def main(run, md, png):
    J = json.load(open(os.path.join(run, 'fardet.json'), encoding='utf-8')); S = J['samples']
    for i, d in enumerate(S): d['_i'] = i
    G = {'humans': lambda d: d['kind'] == 'human', 'non-humans': lambda d: d['kind'] == 'nonhuman'}
    neg_all = lambda d: d['kind'] in ('empty', 'empty switch', 'ghost'); emp = lambda d: d['kind'] == 'empty'
    res = {}; L = []
    L.append('| group | method | ' + ' | '.join(BANDS) + ' |'); L.append('|---|---|' + '---|' * len(BANDS))
    for g, sel in G.items():
        for m in M:
            cells = []
            for b in range(4):
                P = [d[m] for d in S if sel(d) and d['band'] == b]; N = [d[m] for d in S if neg_all(d) and d['band'] == b]; E = [d[m] for d in S if emp(d) and d['band'] == b]
                a, t = auc(P, N), tpr5(P, E); res[(g, m, b)] = a; cells.append(f'{f(a)} / {f(t)}')
            L.append(f'| {g} | {NAME[m]} | ' + ' | '.join(cells) + ' |')
        cnt = []
        for b in range(4):
            P = [d for d in S if sel(d) and d['band'] == b]; cnt.append(f"{len(set(d['thing'] for d in P))} things / {len(P)} crops")
        L.append(f'| {g} | *positives* | ' + ' | '.join(cnt) + ' |')
    cnt = []
    for b in range(4):
        N = [d for d in S if neg_all(d) and d['band'] == b]; k = {x: sum(d['kind'] == x for d in N) for x in ('empty', 'empty switch', 'ghost')}
        cnt.append(f"{k['empty']} empty / {k['empty switch']} sw / {k['ghost']} ghost")
    L.append('| all | *negatives (crops)* | ' + ' | '.join(cnt) + ' |')
    # switches: objects at a switch vs empty switch echoes (TPR at 5 % FPR on the empty switch echoes here)
    W = ['', '| switches: object at switch vs empty switch | method | ' + ' | '.join(BANDS) + ' |', '|---|---|' + '---|' * len(BANDS)]
    for m in M:
        cells = []
        for b in range(4):
            P = [d[m] for d in S if d.get('atsw') and d['band'] == b]; N = [d[m] for d in S if d['kind'] == 'empty switch' and d['band'] == b]
            a, t = auc(P, N), tpr5(P, N); res[('switch', m, b)] = a; cells.append(f'{f(a)} / {f(t)}')
        W.append(f'| switches | {NAME[m]} | ' + ' | '.join(cells) + ' |')
    cnt = []
    for b in range(4):
        P = [d for d in S if d.get('atsw') and d['band'] == b]; N = [d for d in S if d['kind'] == 'empty switch' and d['band'] == b]
        cnt.append(f"{len(set(d['thing'] for d in P))} th / {len(P)} vs {len(set(d['thing'] for d in N))} echoes / {len(N)}")
    W.append('| switches | *counts* | ' + ' | '.join(cnt) + ' |')
    # empty switch vs empty track: does the method fire on an empty switch?
    W += ['', '| empty switch vs plain empty track (AUC; 0.5 = no false fire) | ' + ' | '.join(BANDS) + ' |', '|---|' + '---|' * len(BANDS)]
    for m in M:
        W.append(f'| {NAME[m]} | ' + ' | '.join(f(auc([d[m] for d in S if d['kind'] == 'empty switch' and d['band'] == b], [d[m] for d in S if emp(d) and d['band'] == b])) for b in range(4)) + ' |')
    # held-out subsets: humans from HELD + ride vs LORO lying; ride alone
    R = ['', '| ride only (test; tripod + two workers vs ride empty / switch) | method | ' + ' | '.join(BANDS) + ' |', '|---|---|' + '---|' * len(BANDS)]
    for m in M:
        cells = []
        for b in range(4):
            P = [d[m] for d in S if d['pk'] == 'ride' and d['kind'] in ('human', 'nonhuman') and d['band'] == b]; N = [d[m] for d in S if d['pk'] == 'ride' and neg_all(d) and d['band'] == b]
            cells.append(f'{f(auc(P, N))} (n {len(P)}/{len(N)})')
        R.append(f'| ride | {NAME[m]} | ' + ' | '.join(cells) + ' |')
    lat = J['latency_ms']
    T = ['| method | ms per crop (batch 1, ' + str(lat.get('gpu')) + ') |', '|---|---|'] + [f'| {NAME[m]} | {lat[m]} |' for m in M]
    out = dict(table='\n'.join(L), switch='\n'.join(W), ride='\n'.join(R), latency='\n'.join(T), n=len(S), prompts=J['prompts'])
    json.dump({f'{k[0]}|{k[1]}|{k[2]}': v for k, v in res.items()}, open(os.path.join(run, 'auc.json'), 'w', encoding='utf-8'))
    open(md, 'w', encoding='utf-8').write(json.dumps(out, indent=1)); figure(S, res, run, png); print('\n'.join(L + W + R + T))


def figure(S, res, run, png):
    import cv2
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    fig = plt.figure(figsize=(17, 12)); x = np.arange(4); col = dict(dtxt='C3', knn='C0', m2f='C2', owl='C1', hole='C7')
    for k, g in enumerate(['humans', 'non-humans', 'switch']):
        a = fig.add_subplot(3, 3, k + 1)
        for m in M: a.plot(x, [res.get((g, m, b)) if res.get((g, m, b)) is not None else np.nan for b in range(4)], 'o-', color=col[m], label=NAME[m], lw=2 if m == 'dtxt' else 1.2)
        a.axhline(0.5, color='k', ls=':', lw=1); a.set_xticks(x); a.set_xticklabels(BANDS); a.set_ylim(0, 1); a.set_xlabel('range band (m)'); a.set_ylabel('AUC')
        a.set_title({'humans': 'humans vs empty track / empty switch / ghost', 'non-humans': 'non-humans vs the same negatives', 'switch': 'object at a switch vs empty switch echo'}[g], fontsize=10)
        if k == 0: a.legend(fontsize=8, loc='lower left')
    rng = np.random.RandomState(1); ex = []
    for kind in ('human', 'nonhuman', 'empty switch', 'empty'):
        for b in (1, 2, 3):
            c = [d for d in S if d['kind'] == kind and d['band'] == b]
            if c: ex.append(c[rng.randint(len(c))])
    n = len(ex); cols = 6; rows = int(np.ceil(n / cols))
    for j, d in enumerate(ex):
        a = fig.add_axes([0.03 + (j % cols) * 0.16, 0.36 - (j // cols) * 0.33 / max(rows, 1) * 1.0, 0.14, 0.30 / max(rows, 1) * 0.82])
        im = cv2.imread(os.path.join(run, 'crops', f"{d.get('crop', d['_i']):05d}.jpg"))
        if im is not None: a.imshow(im[..., ::-1])
        a.plot([192], [0.73 * 384], 'y+', ms=10); a.set_xticks([]); a.set_yticks([])
        a.set_title(f"{d['kind']} {d['thing'].split(':')[0]} {d['z']:.0f} m\ntxt {d['dtxt']:.1f} knn {d['knn']:.2f} m2f {d['m2f']:.2f}\nowl {d['owl']:.2f} hole {d['hole']:.2f}", fontsize=7)
    fig.savefig(png, dpi=95); plt.close(fig)


if __name__ == '__main__': main(*sys.argv[1:4])
