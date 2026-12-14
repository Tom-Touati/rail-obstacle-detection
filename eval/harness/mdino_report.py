"""mdino: tables + figure from mdino.py's mdino.json (fardet's samples + the 'mdino' score), maps.npz and the strip thumbnails.
Same metrics as fardet_report.py (AUC Mann-Whitney; TPR at 5 % FPR, threshold = 95th pct of the band's EMPTY-track crops; switches: on the
empty switch echoes).    python mdino_report.py OUT_DIR OUT.md OUT.png        Never reads evaluate.py."""
import json, os, sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fardet_report import auc, tpr5, f

M = ['mdino2', 'mdino2_1x1', 'mdino2_2x3', 'mdino2_2x5', 'mdino', 'dtxt', 'knn', 'm2f', 'owl', 'hole']
NAME = dict(mdino2='masked ROI DINOv3, local only, combined (new)', mdino2_1x1='  - hidden 1 patch only', mdino2_2x3='  - hidden 2x3 (0.3 ROI) only',
            mdino2_2x5='  - hidden 2x5 (0.5 ROI) only', mdino='masked patch + attentive track pooling (new)', dtxt='dino.txt prompts', knn='DINOv3 k-NN (LORO store)', m2f='Mapillary thing px', owl='OWLv2 detector', hole='rail hole (Mapillary rail)')
BANDS = ['0-150', '150-300', '300-500', '500-700']


def main(run, md, png):
    fn = os.path.join(run, 'mdino.json') if os.path.exists(os.path.join(run, 'mdino.json')) else os.path.join(run, 'mdino2.json')
    J = json.load(open(fn, encoding='utf-8')); S0 = J['samples']; global M; M = [m for m in M if any(d.get(m) is not None for d in S0)]
    S = [d for d in S0 if all(d.get(m) is not None for m in M)]
    for i, d in enumerate(S0): d['_j'] = i
    G = {'humans': lambda d: d['kind'] == 'human', 'non-humans': lambda d: d['kind'] == 'nonhuman', 'switch': lambda d: d.get('atsw')}
    negall = lambda d: d['kind'] in ('empty', 'empty switch', 'ghost'); emp = lambda d: d['kind'] == 'empty'; esw = lambda d: d['kind'] == 'empty switch'
    res = {}; L = [f'Samples with a strip: {len(S)} of {len(S0)} (fardet scored set; all methods below on the SAME {len(S)}).', '',
                   '| group | method | ' + ' | '.join(BANDS) + ' |', '|---|---|' + '---|' * 4]
    for g, sel in G.items():
        for m in M:
            cells = []
            for b in range(4):
                P = [d[m] for d in S if sel(d) and d['band'] == b]
                if g == 'switch': N = [d[m] for d in S if esw(d) and d['band'] == b]; E = N
                else: N = [d[m] for d in S if negall(d) and d['band'] == b]; E = [d[m] for d in S if emp(d) and d['band'] == b]
                a, t = auc(P, N), tpr5(P, E); res[(g, m, b)] = a; cells.append(f'{f(a)} / {f(t)}')
            L.append(f"| {g} | {'**' if m in ('mdino', 'mdino2') else ''}{NAME[m]}{'**' if m in ('mdino', 'mdino2') else ''} | " + ' | '.join(cells) + ' |')
        cnt = []
        for b in range(4):
            P = [d for d in S if sel(d) and d['band'] == b]
            if g == 'switch': cnt.append(f"{len(set(d['thing'] for d in P))} th / {len(P)} vs {len(set(d['thing'] for d in S if esw(d) and d['band'] == b))} echoes / {sum(esw(d) and d['band'] == b for d in S)}")
            else: cnt.append(f"{len(set(d['thing'] for d in P))} things / {len(P)} crops")
        L.append(f'| {g} | *counts* | ' + ' | '.join(cnt) + ' |')
    cnt = []
    for b in range(4):
        N = [d for d in S if negall(d) and d['band'] == b]; k = {x: sum(d['kind'] == x for d in N) for x in ('empty', 'empty switch', 'ghost')}
        cnt.append(f"{k['empty']} empty / {k['empty switch']} sw / {k['ghost']} ghost")
    L.append('| all | *negatives (crops)* | ' + ' | '.join(cnt) + ' |'); L += ['', '| empty switch vs plain empty track (AUC; 0.5 = no false fire) | ' + ' | '.join(BANDS) + ' |', '|---|' + '---|' * 4]
    for m in M:
        L.append(f'| {NAME[m]} | ' + ' | '.join(f(auc([d[m] for d in S if esw(d) and d['band'] == b], [d[m] for d in S if emp(d) and d['band'] == b])) for b in range(4)) + ' |')
    open(md, 'w', encoding='utf-8').write('\n'.join(L) + '\n'); json.dump({f'{a}|{b}|{c}': v for (a, b, c), v in res.items()}, open(os.path.join(run, 'auc.json'), 'w', encoding='utf-8'))
    # ---- figure
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    maps = np.load(os.path.join(run, 'maps2.npz')); fig = plt.figure(figsize=(18, 11)); x = np.arange(4)
    col = dict(mdino2='#d62728', mdino2_1x1='#f4a3a3', mdino2_2x3='#e57373', mdino2_2x5='#b71c1c', mdino='#8c564b', dtxt='#1f77b4', knn='#9467bd', m2f='#2ca02c', owl='#ff7f0e', hole='#7f7f7f')
    for k, g in enumerate(G):
        ax = fig.add_subplot(2, 3, k + 1)
        for m in M:
            y = [res[(g, m, b)] if res[(g, m, b)] is not None else np.nan for b in range(4)]
            ax.plot(x, y, 'o-', color=col[m], lw=3 if m == 'mdino2' else (0.8 if m.startswith('mdino2_') else 1.3), ls='--' if m.startswith('mdino2_') else '-', label=NAME[m])
        ax.axhline(0.5, color='k', ls=':', lw=0.8); ax.set_xticks(x); ax.set_xticklabels(BANDS); ax.set_ylim(0, 1.02); ax.set_xlabel('range band (m)'); ax.set_ylabel('AUC')
        ax.set_title({'humans': 'humans vs all negatives', 'non-humans': 'non-humans vs all negatives', 'switch': 'object at switch vs empty switch'}[g])
        if k == 0: ax.legend(fontsize=8, loc='lower left')
    # examples: a person, a small non-human, an object at a switch, an empty switch, plain track (fixed pick: the median-range sample of each kind in 150-300 m, else any band)
    picks = []
    for lab, sel in [('person', lambda d: d['kind'] == 'human' and not d.get('lying')), ('small object', lambda d: d['kind'] == 'nonhuman' and d.get('cls') in ('box', 'branch', 'bicycle')),
                     ('object at switch', lambda d: d.get('atsw')), ('empty switch', esw), ('plain track', emp)]:
        C = [d for d in S if sel(d) and d['band'] == 1] or [d for d in S if sel(d)]
        if C: C = sorted(C, key=lambda d: d['z']); picks.append((lab, C[len(C) // 2]))
    th = {}
    for i, (lab, d) in enumerate(picks):
        pn = d['pk'].split('~')[0]
        if pn not in th: th[pn] = np.load(os.path.join(run, pn + '.npz'))
        z = th[pn]; b = int(np.nonzero(z['i'] == d['i'])[0][0]); T = z['thumbs'][b][..., ::-1]; Zm = maps[str(d['_j'])].astype(np.float32)
        ax = fig.add_subplot(2, 10, 11 + 2 * i); ax.imshow(T); ax.set_xticks([]); ax.set_yticks([])
        r0, r1 = d['mdino2_rows']; ax.axhspan(r0 * 8, (r1 + 1) * 8, color='yellow', alpha=0.18); ax.set_title(f"{lab}\n{d['thing']} {d['z']:.0f} m", fontsize=8)
        ax = fig.add_subplot(2, 10, 12 + 2 * i); im = ax.imshow(Zm, cmap='magma', vmin=-1, vmax=6, aspect='auto'); ax.set_xticks([]); ax.set_yticks([])
        ax.add_patch(plt.Rectangle((-0.5, r0 - 0.5), 5, r1 - r0 + 1, fill=False, ec='cyan', lw=1.2)); ax.set_title(f"score {d['mdino2']:.2f}", fontsize=8)
    fig.suptitle('masked ROI DINOv3 reconstruction, local only (red, thick; dashed = single block sizes) vs the 5 fardet methods; bottom: strip (far at top), combined normalised error of the 5 ROI columns (between the rails), cyan = echo rows', fontsize=11)
    fig.tight_layout(); fig.savefig(png, dpi=90); print('ok')


if __name__ == '__main__':
    main(*sys.argv[1:4])
