"""mdino_norm_fit (14 Dec): three normalisations of the in-rails summed error (q99, 5 ROI columns) -> features alone and in small logistic
regressions; headline = object AT a switch vs EMPTY switch (ROC AUC per band and pooled, ROC curves). Fixed by reasoning, before any score:
  base  s = log1p(summed excess error, m^2-weighted) of the in-rails component at the echo (mdino_cc, CC_COLS 5-9)
  A     log1p(summed / number of ROI patches in the echo's foot rows (rows x 5)): mean error per available rail patch
  B     (s - m(log z)) / v(log z): m, v = quadratic fits (vs log-range) of the mean and of 1.2533 x mean |residual| of s on clear track of the
        fold's TRAINING strips (mdino_norm.py); LORO recordings use the fold that never saw them, HELD the mean of the 3 folds' values
  C     rolling, causal, label-free: s of every 2nd earlier picture of the same package at every strip row (mdino_norm.py), only pictures with
        t_i - W <= t < t_i; values whose range is within +-1 log-bin (bin 0.14 = one patch row, so +-20 % range) of the echo; z = (s - median)
        / max(1.4826 MAD, 0.25) (floor: most clear scores are 0). W = 10 s and 30 s. Fewer than 5 values -> falls back to B (counted).
  fits  logistic (L2, standardised): [log1p area m^2, feature, log range]; two training targets, both LORO (fit without the scored recording;
        HELD by the fit on all LORO recordings): 'all' = things vs all negatives (as before), 'sw' = objects at a switch vs empty switch echoes.
    python mdino_norm_fit.py OUT MD PNG       Never reads evaluate.py."""
import json, os, sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fardet_report import auc, tpr5, f
from mdino_cc import logreg, LORO, HELD

DATA = os.environ.get('HARNESS_DATA', os.path.expanduser('~/harness_dino/data'))
GROUP = lambda r: 'rg05' if r.startswith('rg05') else ('rg57' if r.startswith('rg57') else r)


def main(out, md, png):
    S = json.load(open(os.path.join(out, 'cc_samples_c5.json'), encoding='utf-8')); S7 = {d['_j']: d for d in json.load(open(os.path.join(out, 'cc_samples_c7.json'), encoding='utf-8'))}
    pks = sorted(os.path.basename(q)[:-4] for q in os.listdir(out) if q.startswith('x_') and q.endswith('.npz'))
    groups = sorted({GROUP(p[2:].split('_')[0]) for p in pks if p[2:].split('_')[0] not in HELD and GROUP(p[2:].split('_')[0]) not in {GROUP(h) for h in HELD}}); fold = {g: k % 3 for k, g in enumerate(groups)}
    B = np.load(os.path.join(out, 'norm_B.npy')); fitB = {}
    for k in range(3):
        b = B[B[:, 0] == k]; lz = np.log(b[:, 1]); s = np.log1p(b[:, 2]); cm = np.polyfit(lz, s, 2); cv = np.polyfit(lz, 1.2533 * np.abs(s - np.polyval(cm, lz)), 2); fitB[k] = (cm, cv, len(b))
    zB = lambda k, s, z: (s - np.polyval(fitB[k][0], np.log(z))) / max(np.polyval(fitB[k][1], np.log(z)), 0.05)
    Cs = {}; tt = {}; fallback = {10: 0, 30: 0}
    for d in S:
        pn = d['pk'].split('~')[0]; s = np.log1p(max(d['l99']['promm'], 0)); r = d['rec']; z = d['z']
        d['f_base'] = s; d['f_base7'] = np.log1p(max(S7[d['_j']]['l99']['promm'], 0)) if d['_j'] in S7 else None
        r0, r1 = d['mdino2_rows']; d['f_A'] = np.log1p(max(d['l99']['promm'], 0) / ((r1 - r0 + 1) * 5))
        ks = [fold[GROUP(r)]] if GROUP(r) in fold else [0, 1, 2]; d['f_B'] = float(np.mean([zB(k, s, z) for k in ks]))
        if pn not in Cs:
            fp = os.path.join(out, f'norm_C_{pn}.npz'); Cs[pn] = np.load(fp) if os.path.exists(fp) else None
            tt[pn] = {fr['i']: fr['t'] for fr in json.load(open(os.path.join(DATA, 'packages', pn + '.json'), encoding='utf-8'))['frames']}
        c = Cs[pn]; ti = tt[pn][d['i']]
        for W in (10, 30):
            v = np.array([])
            if c is not None:
                m = (c['t'] < ti) & (c['t'] >= ti - W * 1000)
                if m.any():
                    sc = c['sc'][m]; zb = np.floor(np.log(c['zr']) / 0.14); kb = np.floor(np.log(z) / 0.14); cols = np.abs(zb - kb) <= 1; v = sc[:, cols].ravel(); v = np.log1p(np.maximum(v[np.isfinite(v)], 0))
            if len(v) >= 5: med = np.median(v); d[f'f_C{W}'] = float((s - med) / max(1.4826 * np.median(np.abs(v - med)), 0.25))
            else: d[f'f_C{W}'] = d['f_B']; fallback[W] += 1
    isth = lambda d: d['kind'] in ('human', 'nonhuman'); isneg = lambda d: d['kind'] in ('empty', 'empty switch', 'ghost'); esw = lambda d: d['kind'] == 'empty switch'
    FE = ['base', 'A', 'B', 'C10', 'C30']
    for tgt, pos, neg in (('all', isth, isneg), ('sw', lambda d: bool(d.get('atsw')), esw)):
        T = [d for d in S if pos(d) or neg(d)]; y = np.array([1.0 if pos(d) else 0.0 for d in T]); R = np.array([d['rec'] for d in T])
        for fe in FE:
            fx = lambda d: [np.log1p(d['l99']['area']), d[f'f_{fe}'], np.log(d['z'])]; X = np.array([fx(d) for d in T])
            for r in sorted({d['rec'] for d in S}):
                fm = np.isin(R, sorted(LORO - {r})) if r in LORO else np.isin(R, sorted(LORO))
                if y[fm].sum() < 3 or (1 - y[fm]).sum() < 3: continue
                pr, w = logreg(X[fm], y[fm])
                for d in S:
                    if d['rec'] == r: d[f'lr_{tgt}_{fe}'] = float(pr(np.array([fx(d)]))[0])
    M = [('f_base', 'summed error (m^2), 5 cols - plain'), ('f_base7', 'summed error (m^2), 5+2 cols - plain'), ('f_A', 'A: per rail patch'), ('f_B', 'B: z vs clear-track range fit'),
         ('f_C10', 'C: rolling z, 10 s'), ('f_C30', 'C: rolling z, 30 s')] + [(f'lr_{t}_{fe}', f'logistic [{t}] area + {fe} + log z') for t in ('sw', 'all') for fe in FE] + \
        [('mdino2', 'top-2 score (before)'), ('dtxt', 'dino.txt'), ('knn', 'DINOv3 k-NN'), ('m2f', 'Mapillary thing px'), ('owl', 'OWLv2'), ('hole', 'rail hole')]
    Sv = [d for d in S if all(d.get(m) is not None for m, _ in M)]
    BN = ['0-150', '150-300', '300-500', '500-700']
    G = {'switch': (lambda d: bool(d.get('atsw')), esw, esw), 'humans': (lambda d: d['kind'] == 'human', isneg, lambda d: d['kind'] == 'empty'), 'non-humans': (lambda d: d['kind'] == 'nonhuman', isneg, lambda d: d['kind'] == 'empty')}
    L = [f'Samples {len(Sv)} (of {len(S)}); C fell back to B for {fallback[10]} (10 s) / {fallback[30]} (30 s) samples with < 5 earlier values. B fits: ' + ', '.join(f'fold {k}: {fitB[k][2]} clear rows' for k in range(3)), '']
    res = {}
    for g, (pos, neg, emp) in G.items():
        L += [f'### {g}' + (' (HEADLINE: object at a switch vs empty switch)' if g == 'switch' else ''), '', '| method | ' + ' | '.join(BN) + ' | pooled |', '|---|' + '---|' * 5]
        for m, nm in M:
            cells = []
            for b in list(range(4)) + [None]:
                P = [d[m] for d in Sv if pos(d) and (b is None or d['band'] == b)]; N = [d[m] for d in Sv if neg(d) and (b is None or d['band'] == b)]; E = [d[m] for d in Sv if emp(d) and (b is None or d['band'] == b)]
                a, t = auc(P, N), tpr5(P, E); res[(g, m, b)] = a; cells.append(f'{f(a)} / {f(t)}')
            L.append(f"| {'**' if g == 'switch' and m.startswith('f_') else ''}{nm}{'**' if g == 'switch' and m.startswith('f_') else ''} | " + ' | '.join(cells) + ' |')
        cnt = []
        for b in list(range(4)) + [None]:
            P = [d for d in Sv if pos(d) and (b is None or d['band'] == b)]; N = [d for d in Sv if neg(d) and (b is None or d['band'] == b)]
            cnt.append(f"{len({d['thing'] for d in P})} th / {len(P)} vs {len({d['thing'] for d in N})} / {len(N)}")
        L += ['| *counts (things / samples vs negatives: echoes or tracks / samples)* | ' + ' | '.join(cnt) + ' |', '']
    open(md, 'w', encoding='utf-8').write('\n'.join(L) + '\n'); json.dump({f'{a}|{b}|{c}': v for (a, b, c), v in res.items()}, open(os.path.join(out, 'norm_auc.json'), 'w', encoding='utf-8'))
    # ---- the switch WORD: 'object on switch' if the accumulated in-rails summed error (log1p m^2, mean over pictures i, i-2, i-4) >= a
    # threshold at the equal-error point of objects-at-switch vs empty-switch samples of the OTHER recordings (LORO; HELD: all LORO). EER (not
    # 5 % FPR) because a fold has only ~10 empty-switch echoes. v41j's current word from o_swbar.json (same package, picture, range within tol).
    here = os.path.dirname(os.path.abspath(__file__)); fsw = os.path.join(here, '..', 'v41j_swbar', 'o_swbar.json'); fsw = fsw if os.path.exists(fsw) else os.path.join(here, 'o_swbar.json')
    sw = json.load(open(fsw, encoding='utf-8'))['rows']
    idx = {}
    for r in sw: idx.setdefault((r['pk'], r['k']), []).append(r)
    SW = [d for d in S if d.get('atsw') or esw(d)]; ysw = np.array([1 if d.get('atsw') else 0 for d in SW]); Rsw = np.array([d['rec'] for d in SW]); xs = np.array([d['l99_promm_acc3'] for d in SW])
    for r in sorted(set(Rsw)):
        fm = np.isin(Rsw, sorted(LORO - {r})) if r in LORO else np.isin(Rsw, sorted(LORO)); P, N = xs[fm & (ysw == 1)], xs[fm & (ysw == 0)]
        th = np.unique(np.concatenate([P, N])); err = [abs(np.mean(P < t) - np.mean(N >= t)) for t in th]; thr = float(th[int(np.argmin(err))])
        for d in SW:
            if d['rec'] == r: d['thr'] = thr; d['new'] = d['l99_promm_acc3'] >= thr
    for d in SW:
        m = [x for x in idx.get((d['pk'].split('~')[0], d['i']), []) if abs(x['z'] - d['z']) <= max(5.0, 0.03 * d['z'])]
        d['cur'] = (m[0]['cur'] == 'object on switch') if m and m[0]['cur'] in ('object on switch', 'empty switch') else None
    L += ['### switch WORD decision (accumulated summed error over pictures i, i-2, i-4; LORO equal-error threshold)', '',
          '| band | objects at switch -> \'object on switch\': new | empty switch -> \'empty switch\': new | on samples with a v41j word: obj new / v41j / new OR v41j | empty new / v41j / new OR v41j |', '|---|---|---|---|---|']
    for b in list(range(4)) + [None]:
        O = [d for d in SW if d.get('atsw') and (b is None or d['band'] == b) and 'new' in d]; E = [d for d in SW if esw(d) and (b is None or d['band'] == b) and 'new' in d]
        Oc = [d for d in O if d['cur'] is not None]; Ec = [d for d in E if d['cur'] is not None]; fr = lambda L_, c: f'{sum(map(c, L_))}/{len(L_)}'
        L.append(f"| {BN[b] if b is not None else 'all'} | {fr(O, lambda d: d['new'])} | {fr(E, lambda d: not d['new'])} | {fr(Oc, lambda d: d['new'])} / {fr(Oc, lambda d: d['cur'])} / {fr(Oc, lambda d: d['new'] or d['cur'])} | {fr(Ec, lambda d: not d['new'])} / {fr(Ec, lambda d: not d['cur'])} / {fr(Ec, lambda d: not (d['new'] or d['cur']))} |")
    L += ['', 'Thresholds per left-out recording (log1p summed m^2): ' + ', '.join(sorted({f"{d['rec']} {d['thr']:.2f}" for d in SW if 'thr' in d})), '']
    open(md, 'w', encoding='utf-8').write('\n'.join(L) + '\n')
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    fig, axs = plt.subplots(1, 3, figsize=(18, 5.6)); pos, neg, _ = G['switch']
    def roc(m, sel=lambda d: True):
        P = np.array([d[m] for d in Sv if pos(d) and sel(d)]); N = np.array([d[m] for d in Sv if neg(d) and sel(d)]); th = np.unique(np.concatenate([P, N]))[::-1]
        return [0] + [float(np.mean(N >= t)) for t in th], [0] + [float(np.mean(P >= t)) for t in th]
    sty = dict(f_base=('#d62728', '-', 2.5), f_A=('#ff7f0e', '-', 1.5), f_B=('#2ca02c', '-', 1.5), f_C10=('#9467bd', '-', 1.5), f_C30=('#8c564b', '-', 2), lr_sw_C30=('#17becf', '--', 1.5), lr_sw_base=('#e377c2', '--', 1.5), mdino2=('k', ':', 2), owl=('#1f77b4', ':', 1.2), m2f=('#bcbd22', ':', 1.2))
    nmd = dict(M)
    for ax, (ttl, sel) in zip(axs, [('pooled 0-700 m', lambda d: True), ('0-300 m', lambda d: d['band'] <= 1), ('300-700 m', lambda d: d['band'] >= 2)]):
        for m, (c, ls, lw) in sty.items():
            x, y = roc(m, sel); a = auc([d[m] for d in Sv if pos(d) and sel(d)], [d[m] for d in Sv if neg(d) and sel(d)]); ax.plot(x, y, ls, color=c, lw=lw, label=f'{nmd[m]} ({f(a)})')
        ax.plot([0, 1], [0, 1], color='grey', lw=0.6); ax.set_xlabel('FPR (empty switch samples)'); ax.set_ylabel('TPR (object at switch samples)'); ax.set_title(f'object at switch vs empty switch, {ttl}'); ax.legend(fontsize=7, loc='lower right')
    fig.tight_layout(); fig.savefig(png, dpi=90); print('ok')


if __name__ == '__main__':
    main(*sys.argv[1:4])
