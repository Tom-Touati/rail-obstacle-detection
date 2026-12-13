"""Round-2 picture and word table for v41j: python plot_r2_v41j.py OUT_JPG v38i.csv:v38i r1.csv:r1 r2.csv:r2 [...]
Confidence over range for the near worker r3, far worker r1, tripod r0 and switch-2 echo r2 (ride ids as in runs/night2/k_v41i.md), one colour per run,
and per run the class words of those ids with the frame index where each word first appears. Never reads evaluate.py; no labels used."""
import csv, json, sys, collections
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt

out = sys.argv[1]; runs = [a.rsplit(':', 1) for a in sys.argv[2:]]; IDS = [('r3', 'near worker r3'), ('r1', 'far worker r1'), ('r0', 'tripod r0'), ('r2', 'switch-2 echo r2 (false)')]
COL = ['#1f77b4', '#ff7f0e', '#d62728', '#2ca02c']; W = {}
fig, axs = plt.subplots(1, 4, figsize=(20, 4.2))
for (p, n), col in zip(runs, COL):
    R = list(csv.DictReader(open(p, encoding='utf-8'))); t0 = sorted({int(r['time_ms']) for r in R})
    W[n] = {}
    for i, _ in IDS:
        rows = [r for r in R if r['object_id'] == i]; ch = []
        for r in rows:
            if not ch or ch[-1][0] != r['class']: ch.append((r['class'], round(float(r['range_m']))))
        W[n][i] = dict(counts=dict(collections.Counter(r['class'] for r in rows)), changes=ch[:8])
    W[n]['empty_switch_ids'] = dict(collections.Counter(r['object_id'] for r in R if r['class'] == 'empty switch'))
    W[n]['on_switch_ids'] = dict(collections.Counter(r['object_id'] for r in R if r['class'] == 'object on switch'))
    for ax, (i, lab) in zip(axs, IDS):
        x = [(float(r['range_m']), float(r['confidence'])) for r in R if r['object_id'] == i]
        if x: ax.plot([a for a, b in x], [b for a, b in x], '.', ms=2.5, color=col, label=n)
        ax.set_title(lab)
for ax in axs:
    ax.axhline(0.30, color='k', lw=0.6, ls=':'); ax.set_xlim(1000, 0); ax.set_ylim(0, 1); ax.set_xlabel('range m'); ax.grid(alpha=0.3)
axs[0].set_ylabel('confidence'); axs[0].legend(fontsize=8, markerscale=4)
fig.suptitle('v41j round 2 vs round 1 vs v38i (ride, live): confidence over range (dotted 0.30 = alarm line)')
fig.tight_layout(); fig.savefig(out, dpi=80)
print(json.dumps(W, indent=1))
