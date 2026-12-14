"""o_mdino_cc2.png: AUC vs band, components restricted to the 5 ROI columns vs 5+2 columns (q99), vs the top-2 score and the 5 fardet methods.
    python mdino_cc2_fig.py DIR OUT.png        Never reads evaluate.py."""
import json, os, sys
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt; import numpy as np
d = sys.argv[1]; A = {t: json.load(open(os.path.join(d, f'cc_auc{t}.json'), encoding='utf-8'))['res'] for t in ('_c5', '_c7')}
B = ['0-150', '150-300', '300-500', '500-700']; G = ['humans', 'non-humans', 'switch']; x = np.arange(4)
fig, axs = plt.subplots(1, 3, figsize=(17, 5.2))
for ax, g in zip(axs, G):
    get = lambda t, m: [A[t].get(f'{g}|{m}|{b}') if A[t].get(f'{g}|{m}|{b}') is not None else np.nan for b in range(4)]
    for t, ls in (('_c5', '-'), ('_c7', '--')):
        lab = '5 ROI cols' if t == '_c5' else '5+2 cols'
        ax.plot(x, get(t, 'l99_promm'), ls, marker='o', color='#d62728', lw=2.5, label=f'summed error m2, {lab}')
        ax.plot(x, get(t, 'l99_two'), ls, marker='s', color='#ff7f0e', lw=1.3, label=f'logistic area+summed, {lab}')
        ax.plot(x, get(t, 'l99_acc3'), ls, marker='^', color='#8c564b', lw=1.3, label=f'3 features, 3 pictures, {lab}')
    ax.plot(x, get('_c5', 'mdino2'), ':', marker='o', color='k', lw=2, label='top-2 score (before)')
    best = [np.nanmax([A['_c5'].get(f'{g}|{m}|{b}') or np.nan for m in ('dtxt', 'knn', 'm2f', 'owl', 'hole')]) for b in range(4)]
    ax.plot(x, best, '-', marker='x', color='#1f77b4', lw=1, label='best of the 5 fardet methods (per band)')
    ax.axhline(0.5, color='grey', ls=':', lw=0.8); ax.set_xticks(x); ax.set_xticklabels(B); ax.set_ylim(0, 1.02); ax.set_title(g); ax.set_ylabel('AUC'); ax.set_xlabel('range band (m)')
axs[0].legend(fontsize=7, loc='lower left')
fig.suptitle('component scoring restricted to the rails (q99 level): 5 ROI columns (solid) vs 5 + 1 column each side (dashed); LORO / HELD test', fontsize=11)
fig.tight_layout(); fig.savefig(sys.argv[2], dpi=90); print('ok')
