"""Picture grid: confidence over true range per object, v38e vs fixes vs the clamp; v38e's dips marked by cause.
    python eval/dips/plot_dips.py dips.json OUT.jpg [extra.json: {name: {oid: [[z, conf], ...]}}]"""
import json, sys
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
d = json.load(open(sys.argv[1], encoding='utf-8')); extra = json.load(open(sys.argv[3], encoding='utf-8')) if len(sys.argv) > 3 else {}
CC = {'evidence flicker (far crop looked, no peak)': '#e8590c', 'evidence flicker (still seen, weaker score/share)': '#f08c00', 'occlusion / ownership by the near worker': '#7048e8',
      'evidence gone (no detector hit; far crop not a looker for it)': '#c2255c', 'hand-over far crop -> whole frame': '#1098ad', 'radar term fell': '#2b8a3e'}
fig, ax = plt.subplots(1, 4, figsize=(24, 6.2)); used = set()
for a, oid in zip(ax, ['r3', 'r1', 'r0', 'r2']):
    o = d['objects'][oid]; z = o['z']
    a.plot(z, o['conf'], color='#495057', lw=1.4, label='v38e (live run)')
    if 'd38h' not in extra: a.plot(z, o['fixes']['hold']['conf'], color='#1c7ed6', lw=1.2, label="miss = missing, held (replay of d38h)")
    if 'd38c' not in extra: a.plot(z, o['fixes']['clamp']['conf'], color='#d6336c', lw=1.0, ls='--', label='monotone clamp (replay)')
    LB = {'d38o': "d38o miss_hold='own' (harness)", 'd38h': "d38h miss_hold='all' (harness)", 'd38c': 'd38c monotone clamp, baseline (harness)'}
    for n, col in [('d38o', '#2f9e44'), ('d38h', '#1c7ed6'), ('d38c', '#d6336c')]:
        if n in extra and oid in extra[n]:
            zz, cc = zip(*extra[n][oid]); a.plot(zz, cc, color=col, lw=1.2, ls='--' if n == 'd38c' else '-', label=LB[n])
    for q in o['dips']:
        col = CC.get(q['cause'], 'k'); a.axvspan(q['z1'], q['z0'], color=col, alpha=0.18, lw=0)
        a.annotate('', xy=(q['z1'], q['c1']), xytext=(q['z0'], q['c0']), arrowprops=dict(arrowstyle='->', color=col, lw=1.4)); used.add(q['cause'])
    a.axhline(0.30, color='#c92a2a', ls=':', lw=0.8); a.axhline(0.68, color='#868e96', ls=':', lw=0.8)
    a.set_xlim(min(800, max(z)) , 0); a.set_ylim(0.15, 1.0); a.grid(alpha=0.25); a.set_xlabel('true range m (hindsight labels, axis only)')
    a.set_title(f"{oid} {o['name']}: v38e {len(o['dips'])} dips >= 0.05\nheld(all) {o['fixes']['hold']['n_dips']}, clamp {o['fixes']['clamp']['n_dips']}; s >= 0.68: v38e {o['fixes']['v38e']['s_068']} / held {o['fixes']['hold']['s_068']} / clamp {o['fixes']['clamp']['s_068']}" + (f" / own {extra['_s068'][oid]}" if '_s068' in extra else ''), fontsize=10)
ax[0].set_ylabel('confidence'); ax[0].legend(fontsize=8, loc='upper left')
from matplotlib.patches import Patch
fig.legend([Patch(color=CC[c], alpha=0.5) for c in CC if c in used], [c for c in CC if c in used], loc='lower center', ncol=3, fontsize=9, title="v38e dip cause (shaded span, arrow = peak -> trough)")
fig.suptitle('Why v38e\'s confidence dips (ride, live run side log): every dip is the CAMERA term falling at ALPHA in pictures with no detector hit; the radar term never fell', fontsize=12)
plt.tight_layout(rect=(0, 0.1, 1, 0.95)); plt.savefig(sys.argv[2], dpi=85); print('wrote', sys.argv[2])
