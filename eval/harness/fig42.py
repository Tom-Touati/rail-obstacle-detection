"""o_v42.png: switch-word timelines (v41j vs v42) for every switch row of the replays, coloured by the package label, + latency.
    python fig42.py CMP_DEV.json CMP_HELD.json OUT.png [LIVE_V41J.run.json LIVE_V42.run.json]      Never reads evaluate.py."""
import json, sys

import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt; import numpy as np

C = [json.load(open(p, encoding='utf-8')) for p in sys.argv[1:3]]; out = sys.argv[3]; live = sys.argv[4:6]
W = {}
for c in C: W.update(c['words'])
keys = sorted(W, key=lambda k: (k.split('|')[0] != 'ride', k))
keys = [k for k in keys if any(l in ('object', 'empty') for l in W[k]['label']) or k.startswith('ride')]
n = len(keys); fig = plt.figure(figsize=(16, 0.32 * n + 4.5)); ax = fig.add_axes([0.26, 0.28, 0.72, 0.7])
for y, k in enumerate(keys):
    w = W[k]; i = np.array(w['i']); lab = max(set(w['label']), key=w['label'].count)
    for dy, ws, a in ((0.18, w['old'], 0.9), (-0.18, w['new'], 0.9)):
        c = ['#d62728' if x == 'object on switch' else '#1f77b4' for x in ws]; ax.scatter(i, np.full(len(i), y + dy), c=c, s=6, marker='s', alpha=a)
    ax.text(-3, y, f"{k.replace('|', ' ')} [{lab}]", ha='right', va='center', fontsize=6.5, color='#d62728' if lab == 'object' else '#1f77b4' if lab == 'empty' else 'k')
ax.set_yticks([]); ax.set_ylim(-0.7, n - 0.3); ax.set_xlabel('picture'); ax.set_title("switch word per picture: upper dots v41j, lower dots v42 (red = 'object on switch', blue = 'empty switch'); label after the name", fontsize=9)
ax2 = fig.add_axes([0.26, 0.05, 0.3, 0.16]); ms = [c['ms_summary'] for c in C]
ax2.bar(['median', 'p95', 'switch pics median', 'switch pics p95'], [np.mean([m['median'] for m in ms]), np.mean([m['p95'] for m in ms]), np.mean([m['sw_median'] for m in ms]), np.mean([m['sw_p95'] for m in ms])], color='#9467bd')
ax2.set_ylabel('ms added (replay, GPU)'); ax2.set_title('mdsw milliseconds per picture (harness replays)', fontsize=8); ax2.tick_params(labelsize=7)
if len(live) == 2:
    ax3 = fig.add_axes([0.66, 0.05, 0.3, 0.16]); L = [json.load(open(p, encoding='utf-8')) for p in live]
    def g(j, k):
        t = j.get('on_frame_ms') or j.get('timing') or {}
        return float(t.get(k, np.nan)) if isinstance(t, dict) else np.nan
    for x, (j, nm) in enumerate(zip(L, ('v41j', 'v42'))): ax3.bar([x - 0.2, x + 0.2], [g(j, 'median'), g(j, 'p95')], width=0.35, color=['#2ca02c', '#98df8a'])
    ax3.set_xticks([0, 1]); ax3.set_xticklabels(['v41j live', 'v42 live']); ax3.set_ylabel('on_frame ms (median / p95)'); ax3.tick_params(labelsize=7)
fig.savefig(out, dpi=90); print('ok')
