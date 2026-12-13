import json, sys
import naming38 as naming
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
COL = {'object': '#9aa0a6', 'object at switch': '#f2a900', 'switch': '#2b7bba', 'person': '#d62728', 'infrastructure': '#6a51a3'}
def pic(items, out, title):
    """items = [(label, rows path, track id)]"""
    n = len(items); fig, ax = plt.subplots(n, 1, figsize=(11, 1.15 * n + 0.9), squeeze=False); used = {}
    for a, (lab, path, tid) in zip(ax[:, 0], items):
        T, _ = naming.tracks(path); tr = T.get(tid)
        if not tr: a.text(0.5, 0.5, lab + ': no rows', transform=a.transAxes); continue
        segs = naming.describe(tr)[0]
        for c, z0, z1, i0, i1, p0, p1 in segs:
            col = COL.get(c, '#2ca02c'); used[c] = col; a.axvspan(z1, z0, color=col, alpha=0.35, lw=0)
        a.plot([q[1] for q in tr], [q[3] for q in tr], 'k-', lw=1.2); a.axhline(0.30, color='k', ls=':', lw=0.7)
        a.set_ylim(0, 1); a.set_xlim(max(q[1] for q in tr) + 5, 0); a.set_ylabel('conf', fontsize=7); a.tick_params(labelsize=7)
        a.text(0.005, 0.80, lab, transform=a.transAxes, fontsize=8, weight='bold')
    ax[-1, 0].set_xlabel('range ahead (m); the train approaches from left to right', fontsize=8)
    fig.legend([plt.Rectangle((0, 0), 1, 1, color=c, alpha=0.35) for c in used.values()], list(used), ncol=len(used), loc='upper center', fontsize=8, frameon=False, bbox_to_anchor=(0.5, 0.985))
    fig.suptitle(title, fontsize=9, y=0.999); fig.tight_layout(rect=(0, 0, 1, 0.95)); fig.savefig(out, dpi=110)
