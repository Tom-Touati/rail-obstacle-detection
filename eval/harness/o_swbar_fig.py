"""o_swbar figure: (a) pooled wording per setting, (b) nested choice per held unit vs current, (c) why: the rule's per-picture camera input
(best foot weight, loosest far level) on echoes of objects at switches vs empty switches, (d-i) camera pictures.  python o_swbar_fig.py PREFIX"""
import collections, json, os, sys
sys.path.insert(0, os.getcwd())
import cv2, numpy as np
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from common import package
B = os.path.expanduser('~/night_swbar'); SET = ['S0', 'S1', 'S2', 'S3', 'S4', 'S5']
LAB = {'S0': 'S0 current\n0.025/0.5/3of5', 'S1': 'S1\n2 of 5', 'S2': 'S2\nW 0.3', 'S3': 'S3\nFAR 0.01', 'S4': 'S4\n2of5+W0.3', 'S5': 'S5\nS4+FAR0.01'}


def main():
    pre = sys.argv[1]; o = json.load(open(pre + '.json', encoding='utf-8')); s = json.load(open(pre + '_sum.json', encoding='utf-8')); rows = o['rows']
    fig = plt.figure(figsize=(21, 15)); gs = fig.add_gridspec(3, 3, height_ratios=[1, 1.05, 1.05])
    a = fig.add_subplot(gs[0, 0]); x = np.arange(len(SET)); P = s['pooled']
    v1 = [P[k]['obj_on'] / P[k]['obj_w'] for k in SET]; v2 = [P[k]['emp_ok'] / P[k]['emp_w'] for k in SET]
    a.bar(x - 0.2, v1, 0.4, color='#c0392b', label='objects at switch -> "object on switch"'); a.bar(x + 0.2, v2, 0.4, color='#f47230', label='empty switch -> "empty switch"')
    for i, k in enumerate(SET):
        a.text(i - 0.2, v1[i] + 0.02, f"{P[k]['obj_on']}/{P[k]['obj_w']}", ha='center', fontsize=7); a.text(i + 0.2, v2[i] + 0.02, f"{P[k]['emp_ok']}/{P[k]['emp_w']}", ha='center', fontsize=7)
        a.text(i, -0.17, f"BA {P[k]['ba']:.2f}", ha='center', fontsize=7)
    a.set_xticks(x); a.set_xticklabels([LAB[k] for k in SET], fontsize=7); a.set_ylim(-0.2, 1.05); a.set_title('(a) pooled, rows with a switch word (FAR / W / K of N)'); a.legend(fontsize=7, loc='upper right')
    a = fig.add_subplot(gs[0, 1]); F = s['folds']; U = [u for u in F if F[u]['held'] and (F[u]['held']['obj_w'] or F[u]['held']['emp_w'])]
    xs = np.arange(len(U))
    c0 = [F[u]['held_S0']['obj_on'] for u in U]; c1 = [F[u]['held']['obj_on'] for u in U]; e0 = [F[u]['held_S0']['emp_ok'] for u in U]; e1 = [F[u]['held']['emp_ok'] for u in U]
    a.bar(xs - 0.3, c0, 0.2, color='#e6a0a0', label='obj on switch rows, current'); a.bar(xs - 0.1, c1, 0.2, color='#c0392b', label='obj on switch rows, nested choice')
    a.bar(xs + 0.1, e0, 0.2, color='#f8c9a8', label='empty switch rows right, current'); a.bar(xs + 0.3, e1, 0.2, color='#f47230', label='empty switch rows right, nested choice')
    for i, u in enumerate(U): a.text(i, max(c0[i], c1[i]) + 2, f"chosen {F[u]['chosen']}\n(of {F[u]['held']['obj_w']} obj / {F[u]['held']['emp_w']} empty worded)", ha='center', fontsize=7)
    a.set_xticks(xs); a.set_xticklabels(U); a.set_title('(b) nested leave-one-recording-out: held recording'); a.legend(fontsize=7, loc='upper right'); a.set_ylim(0, 60)
    a = fig.add_subplot(gs[0, 2]); kind = {(r['pk'], r['k'], r['id']): r['kind'] for r in rows}; Q = collections.defaultdict(list)
    for job in ('rg11', 'rg12', 'rg13', 'rg14'):
        L = [json.loads(l) for l in open(f'{B}/swlog_{job}.jsonl', encoding='utf-8')]; W = {(r['pk'], r['k'], r['id']) for r in L if r['t'] == 'w'}
        for r in L:
            if r['t'] == 'e' and (r['pk'], r['k'], r['id']) in W and kind.get((r['pk'], r['k'], r['id'])) in ('object at switch', 'empty switch'):
                Q[kind[(r['pk'], r['k'], r['id'])]].append(max([w for w, src, sc in r['b']] + [r['h'] or 0.0, r['dn'] or 0.0, 0.0]))
    bins = np.linspace(0, 1, 21)
    for k, cc in (('object at switch', '#c0392b'), ('empty switch', '#f47230')):
        q = np.array(Q[k]); a.hist(q, bins=bins, weights=np.ones(len(q)) / max(len(q), 1), alpha=0.6, color=cc, label=f'{k}: {len(q)} worded pictures, {np.mean(q == 0):.0%} with no camera input at all')
    a.axvline(0.5, color='k', ls='--', lw=1); a.axvline(0.3, color='grey', ls=':', lw=1); a.text(0.51, 0.8, 'W 0.5', fontsize=7); a.text(0.31, 0.7, 'W 0.3', fontsize=7)
    a.set_xlabel('best foot weight of a detection at the echo (any far level)'); a.set_ylabel('share of pictures'); a.set_title('(c) why a lower bar barely helps: the input is mostly 0'); a.legend(fontsize=7)
    # pictures
    def pick(pk, cond):
        c = [r for r in rows if r['pk'] == pk and cond(r)]; return c[len(c) // 2] if c else None
    sel = [('rg12 bicycle at switch: S0 empty switch -> S4 object on switch (in-sample gain only)', pick('x_rg12_A', lambda r: r['kind'] == 'object at switch' and r['w_S0'] == 'empty switch' and r['w_S4'] == 'object on switch')),
           ('rg12 bicycle at switch: "empty switch" in every setting', pick('x_rg12_A', lambda r: r['kind'] == 'object at switch' and r['w_S5'] == 'empty switch')),
           ('rg11 box at switch: "object on switch" in every setting', pick('x_rg11_A', lambda r: r['kind'] == 'object at switch' and r['w_S0'] == 'object on switch')),
           ('rg11 empty switch echo: right at S0, flips with S1/S4/S5', pick('x_rg11_A', lambda r: r['kind'] == 'empty switch' and r['w_S0'] == 'empty switch' and r['w_S4'] == 'object on switch')),
           ('rg13 lying bicycle at switch: "empty switch" in every setting', pick('x_rg13_A', lambda r: r['kind'] == 'object at switch' and r['w_S5'] == 'empty switch')),
           ('rg14 ladder at switch: "empty switch" in every setting', pick('x_rg14_A', lambda r: r['kind'] == 'object at switch' and r['w_S5'] == 'empty switch'))]
    for n, (t, r) in enumerate(sel):
        a = fig.add_subplot(gs[1 + n // 3, n % 3]); a.axis('off')
        if r is None: a.set_title(t + ' (none)', fontsize=9); continue
        pk = package(r['pk']); f = pk['frames'][r['k']]; im = cv2.imread(f['img']); g = pk['geometry']
        v = int(round(g['V_H'] + g['F_FOOT'] / max(r['z'], 1.0))); u0 = int(g['U_VP'])
        if im is not None:
            H, Wd = im.shape[:2]; cv2.line(im, (max(0, u0 - 120), v), (min(Wd - 1, u0 + 120), v), (0, 255, 255), 2)
            y0 = max(0, min(v - 170, H - 340)); x0 = max(0, min(u0 - 300, Wd - 600)); a.imshow(cv2.cvtColor(im[y0:y0 + 340, x0:x0 + 600], cv2.COLOR_BGR2RGB))
        a.set_title(f"{t}\n{r['pk']} picture {r['k']}, echo {r['z']:.0f} m (yellow line), conf {r['c']:.2f}; S0 '{r['w_S0']}', S4 '{r['w_S4']}'", fontsize=8)
    fig.tight_layout(); fig.savefig(pre + '.png', dpi=80); print('wrote', pre + '.png')


if __name__ == '__main__':
    main()
