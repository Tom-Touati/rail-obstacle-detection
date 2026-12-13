"""v41j metrics (14 Dec): AUC-ROC of the row confidence per object type, ride and external kept apart (never pooled), from m_auc_dump.py dumps.
Positives: rows on a labelled real thing of the type. Negatives (all types share them): rows on empty switch echoes, ghost / competing echoes,
infrastructure places (ride only) and nothing. AUC = Mann-Whitney (ties count 1/2). Rows, not objects: consecutive rows of one thing are correlated,
so the counts overstate the evidence (the number of distinct things is given too).
    python m_auc.py OUT_PREFIX NAME=dump.json[+dump2.json] ...     -> OUT_PREFIX.md (tables), OUT_PREFIX.json, OUT_PREFIX.png (ROC figure)"""
import json, sys
import numpy as np

TYPES = ['person', 'obstacle', 'small object', 'lying person']
NEG = {'empty switch', 'ghost echo', 'nothing', 'infrastructure'}
BANDS = [('all', 0, 1e9), ('0-150', 0, 150), ('150-300', 150, 300), ('300-700', 300, 700), ('700+', 700, 1e9)]
COL = {'person': '#257de0', 'obstacle': '#f47230', 'small object': '#00b894', 'lying person': '#f2a600'}


def auc(p, n):
    if not len(p) or not len(n): return None
    p, n = np.asarray(p), np.asarray(n); gt = (p[:, None] > n[None, :]).sum(); eq = (p[:, None] == n[None, :]).sum(); return float((gt + 0.5 * eq) / (len(p) * len(n)))


def roc(p, n):
    th = np.unique(np.concatenate([p, n]))[::-1]; tpr = [0.0] + [float((np.asarray(p) >= t).mean()) for t in th]; fpr = [0.0] + [float((np.asarray(n) >= t).mean()) for t in th]; return fpr, tpr


def table(X):
    out = {}
    for s in ('ride', 'ext'):
        Y = [x for x in X if x[0] == s]
        for t in TYPES:
            for b, a0, a1 in BANDS:
                P = [x for x in Y if x[4] == t and a0 <= x[5] < a1]; N = [x for x in Y if x[4] in NEG and a0 <= x[5] < a1]
                if not P: continue
                out[(s, t, b)] = dict(auc=auc([x[6] for x in P], [x[6] for x in N]), n_pos=len(P), n_neg=len(N), things=len({(x[1].split('~')[0], x[4]) for x in P}) if s == 'ext' else None,
                                      neg_kinds={k: sum(1 for x in N if x[4] == k) for k in sorted(NEG)})
    return out


if __name__ == '__main__':
    pre = sys.argv[1]; D = {}
    for a in sys.argv[2:]:
        k, v = a.split('='); D[k] = [x for f in v.split('+') for x in json.load(open(f, encoding='utf-8'))]
    T = {k: table(X) for k, X in D.items()}; L = ['# AUC-ROC of the row confidence per object type (rows; ride and external never pooled)', '']
    f = lambda r: '-' if r is None else ('n/a (%d pos, 0 neg)' % r['n_pos'] if r['auc'] is None else '%.2f (%d / %d)' % (r['auc'], r['n_pos'], r['n_neg']))
    for s, lab in (('ride', 'Ride (own hindsight labels, eval/labels/objects.json)'), ('ext', 'External recordings (eval30 packages and their labels)')):
        L += [f'## {lab}', '', 'AUC (positive rows / negative rows) per range band of the row.', '', '| type | version | ' + ' | '.join(b for b, _, _ in BANDS) + ' |', '|---|---|' + '---|' * len(BANDS)]
        for t in TYPES:
            for k in D:
                if any((s, t, b) in T[k] for b, _, _ in BANDS): L.append(f'| {t} | {k} | ' + ' | '.join(f(T[k].get((s, t, b))) for b, _, _ in BANDS) + ' |')
        L.append('')
        for k in D:
            n = [x for x in D[k] if x[0] == s and x[4] in NEG]; L.append(f'Negatives of {k} ({s}): ' + ', '.join(f'{q} {sum(1 for x in n if x[4] == q)}' for q in sorted(NEG)) + '.')
        L.append('')
    open(pre + '.md', 'w', encoding='utf-8').write('\n'.join(L))
    json.dump({k: {'|'.join(kk): v for kk, v in t.items()} for k, t in T.items()}, open(pre + '.json', 'w', encoding='utf-8'), indent=1)
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    plt.rcParams.update({'font.size': 15, 'axes.titlesize': 17, 'axes.labelsize': 16, 'legend.fontsize': 12.5})
    fig, ax = plt.subplots(1, 2, figsize=(14, 6.6)); ls = dict(zip(D, ['-', '--', ':']))
    for j, (s, lab) in enumerate((('ride', 'Ride'), ('ext', 'External recordings'))):
        A = ax[j]; A.plot([0, 1], [0, 1], color='#bbbbbb', lw=1)
        for t in TYPES:
            for k, X in D.items():
                P = [x[6] for x in X if x[0] == s and x[4] == t]; N = [x[6] for x in X if x[0] == s and x[4] in NEG]
                if not P or not N: continue
                fp, tp = roc(P, N); A.plot(fp, tp, ls[k], color=COL[t], lw=2.4 if ls[k] == '-' else 1.8, label=f'{t}, {k}: AUC {auc(P, N):.2f}')
        A.set_title(lab); A.set_xlabel('false-positive rate (rows on no real thing)'); A.set_ylabel('true-positive rate (rows on the type)'); A.set_xlim(0, 1); A.set_ylim(0, 1.01)
        A.grid(color='#eeeeee'); A.legend(loc='lower right', frameon=False); [A.spines[q].set_visible(False) for q in ('top', 'right')]
    fig.suptitle('Row confidence as a classifier: real thing vs empty switch / ghost echo / nothing (all ranges)', fontsize=16); fig.tight_layout(); fig.savefig(pre + '.png', dpi=130)
    print('\n'.join(L))
