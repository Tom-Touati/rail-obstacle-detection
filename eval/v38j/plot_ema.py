"""j_ema.jpg: python plot_ema.py cmp_ride.json out.jpg  (cmp_stable.py output, versions v38i / v38j)"""
import json, math, sys
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
D = json.load(open(sys.argv[1], encoding='utf-8'))['ride']
ST = {'v38i': ('#888888', '-', 1.6), 'v38j': ('#d62728', '-', 1.0)}
def panel(ax, pre, title):
    for v, (col, ls, lw) in ST.items():
        for key, r in D.get(v, {}).items():
            if not key.startswith(pre): continue
            c = r['curve']; ax.plot([t[1] for t in c], [t[2] for t in c], ls, color=col, lw=lw,
                                    label=f"{v}: dips {r['dips']}, peak {r['peak']:.2f}, s>=.3/.5/.68 {r['s30']}/{r['s50']}/{r['s68']}" + (f", lasting .68 {r['last68']:.0f} m" if r['last68'] else ''))
            ps = [t for t in c if t[3] == 'person']
            if ps: ax.plot([ps[0][1]], [ps[0][2]], 'v', color=col, ms=7)
    for y in (0.3, 0.5, 0.68): ax.axhline(y, color='grey', lw=0.4)
    ax.invert_xaxis(); ax.set_ylim(0, 1); ax.set_xlabel('reported range (m)'); ax.set_ylabel('confidence'); ax.set_title(title, fontsize=10); ax.legend(fontsize=7, loc='upper left')
P = [('r3|', 'near worker r3 (triangle = first "person")'), ('r1|', 'far worker r1'), ('r0|', 'tripod r0'),
     ('r2|', 'r2: empty switch 2 echo (lower is better)'), ('r4|', 'r4: empty switch 4 echo (lower is better)')]
fig, axs = plt.subplots(2, 3, figsize=(18, 10))
for ax, (pre, t) in zip(axs.flat, P): panel(ax, pre, t)
ax = axs.flat[5]; sg = lambda x: 1 / (1 + math.exp(-x)); a = 1 - math.exp(-0.2 / 2.0)
for tgt, nm in ((-0.405, 'radar shelf 0.40'), (-2.0, 'camera prior 0.12')):
    for v, (col, ls, lw) in ST.items():
        L = math.log(9.0); ys = []
        for k in range(40):
            ys.append(sg(L)); d = tgt - L; L += max(-0.12, (a * d) if v == 'v38j' else d)
        ax.plot([0.2 * k for k in range(40)], ys, '-' if tgt > -1 else '--', color=col, lw=lw, label=f'{v}, evidence stops, target {nm}')
ax.axhline(0.5, color='grey', lw=0.4); ax.set_xlabel('seconds after the evidence stops'); ax.set_ylabel('confidence'); ax.set_ylim(0, 1)
ax.set_title('fall from 0.9 (log-odds model): the 0.12 cap binds while the gap > 1.26', fontsize=10); ax.legend(fontsize=7)
fig.suptitle('v38i (grey) vs v38j = v38i + asymmetric EMA on falls, tau 2 s (red); harness rows on the ride; grey lines 0.30 / 0.50 / 0.68', fontsize=12)
fig.tight_layout(); fig.savefig(sys.argv[2], dpi=80, pil_kwargs=dict(quality=85))
