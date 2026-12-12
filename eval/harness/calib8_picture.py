"""Step 8 offline picture: python calib8_picture.py DIR OUT.png [SPLIT]   (DIR holds calib8_eval_same.json; matplotlib)
Left: share of persons named right per size bin for the main views. Middle: AUC object score, persons against the clean negatives.
Right: non-person objects (few: n in the labels) named right, and the share of switch + branch crops given an object name."""
import json, sys

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

VIEWS = [('plain1 raw', 'today (plain)', 'k'), ('plain2 raw', '2 x context', '0.6'), ('ell1o raw', 'ring on the region', 'r'), ('ell1b raw', 'ring on the band stretch (control)', 'salmon'), ('ell2o raw', 'ring, 2 x context', 'darkred'),
         ('mar2o raw', 'attention on the region, 2 x', 'b'), ('blur2o raw', 'blur outside, 2 x', 'c'), ('bandc raw', 'narrow band crop', 'y'), ('rect2m raw', 'long 2 x, straightened + attention', 'g'), ('long2 raw', 'long 2 x', 'lime'), ('tile3 raw', '3 tiles', 'm'), ('plain1 norm', 'today, normalised scores', 'k')]
BINS = ['4-8', '8-12', '12-20', '20-40', '40-80', '80+']

if __name__ == '__main__':
    D, out = sys.argv[1:3]; sp = sys.argv[3] if len(sys.argv) > 3 else 'DEV'; R = json.load(open(f'{D}/calib8_eval_same.json', encoding='utf-8'))['views']; fig, ax = plt.subplots(1, 4, figsize=(22, 5.5))
    for v, lab, col in VIEWS:
        r = R[v][sp]; ls = ':' if v.endswith('norm') else '-'; bs = [b for b in ('1', '2', '3', '4', '5') if b in r and 'person' in r[b]]
        ax[0].plot([int(b) for b in bs], [100 * r[b]['person']['right'] for b in bs], ls, color=col, marker='o', label=lab)
        ba = [b for b in bs if r[b]['person']['auc'] is not None]; ax[1].plot([int(b) for b in ba], [r[b]['person']['auc'] for b in ba], ls, color=col, marker='o')
        bo = [b for b in ('4', '5') if b in r and 'object' in r[b]]; ax[2].plot([int(b) for b in bo], [100 * r[b]['object']['right'] for b in bo], ls, color=col, marker='s')
        bn = [b for b in ('2', '3', '4', '5') if b in r and 'named_switch' in r[b]]; ax[3].plot([int(b) for b in bn], [100 * r[b]['named_switch'] for b in bn], ls, color=col, marker='x')
    n = R['plain1 raw'][sp]
    for a, t in zip(ax, (f'{sp}: persons named right (%)', f'{sp}: AUC, persons vs clean negatives', f"{sp}: non-person objects named right (%)  n = {[n[b]['object']['n'] for b in ('4', '5') if b in n and 'object' in n[b]]}", f'{sp}: switch + branch crops given an object name (%)')):
        a.set_title(t); a.set_xticks(range(1, 6)); a.set_xticklabels(BINS[1:]); a.set_xlabel('pixels per metre at the thing'); a.grid(alpha=.3)
    ax[0].legend(fontsize=8); fig.tight_layout(); fig.savefig(out, dpi=90)
