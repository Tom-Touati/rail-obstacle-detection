"""v41j metrics (14 Dec): the ablation figure / table from m_abl.py's abl.json.   python m_abl_fig.py abl.json OUT.png
One row per ablation: the near / far worker's lasting 'person' range at the version's own fixed-false-alarm threshold (eval30 headline 1x),
with the ride's false-alarm events at 0.30 and the camera-only rows written beside it."""
import json, sys
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt

LAB = {'v41j': 'v41j (submission)', 'a_foot': '(a) soft foot sharing off', 'b_hconf': '(b) RS19 human confirmation off', 'c_holerails': '(c) hole-cuts-both-rails off',
       'd_edge': '(d) edge correction off', 'e_far': '(e) far crop off', 'f_dino': '(f) DINOv3 strip + k-NN off', 'g_swsafe': '(g) sw_safe off', 'h_v38i': '(h) Mapillary whole frame (v38i)'}
A = json.load(open(sys.argv[1], encoding='utf-8')); ks = [k for k in LAB if k in A][::-1]
plt.rcParams.update({'font.size': 14})
fig, ax = plt.subplots(figsize=(15, 0.62 * len(ks) + 1.6))
for y, k in enumerate(ks):
    o = A[k]; n = o['near_person'] or 0; f = o['far_person'] or 0
    ax.plot([min(n, f), max(n, f)], [y, y], color='#dddddd', lw=2, zorder=1)
    ax.scatter([n], [y], s=110, color='#257de0', zorder=3, label='near worker' if y == 0 else None)
    ax.scatter([f], [y], s=110, color='#f47230', marker='D', zorder=3, label='far worker' if y == 0 else None)
    sw = sum(v for kk, v in o.get('words', {}).get('person_near', {}).items() if 'switch' in kk) + sum(v for kk, v in o.get('words', {}).get('person_far', {}).items() if 'switch' in kk) + sum(v for kk, v in o.get('words', {}).get('tripod', {}).items() if 'switch' in kk)
    ax.text(520, y, f"thr {o['thr']:.2f}  |  FA ev {o['fa_events'][2]}  |  cam-only {o.get('cam_only_rows', '-')}  |  sw words {sw}", va='center', fontsize=12.5, color='#191919')
    if not o['near_person']: ax.text(8, y + 0.28, 'near: never', fontsize=11, color='#666666')
ax.set_yticks(range(len(ks))); ax.set_yticklabels([LAB[k] for k in ks]); ax.set_xlim(0, 940); ax.set_xticks(range(0, 501, 100))
ax.set_xlabel("lasting 'person' range on the ride at the fixed false-alarm threshold (m)"); ax.grid(axis='x', color='#eeeeee')
for s in ('top', 'right'): ax.spines[s].set_visible(False)
ax.legend(loc='lower left', frameon=False, bbox_to_anchor=(0.0, 1.0), ncol=2); ax.text(520, len(ks) - 0.25, 'thr = fixed-FA threshold; FA ev = ride false-alarm events at 0.30;\ncam-only = camera-only rows; sw words = switch words\non workers and tripod', fontsize=11, color='#666666'); fig.tight_layout(); fig.savefig(sys.argv[2], dpi=130)
