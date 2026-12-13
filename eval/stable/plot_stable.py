"""h_stable.jpg: python plot_stable.py cmp_stable.json out.jpg  (cmp json: {pk: {version: {key: {curve: [[k, range, conf, class]]}}}})"""
import json, sys
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
D = json.load(open(sys.argv[1], encoding='utf-8'))
ST = {'v38f': ('#888888', ':', 1.2), 'v38g': ('#9467bd', '-', 0.6), 'v38s': ('#1f77b4', '--', 1.0), 'v38h': ('#d62728', '-', 1.3)}
def panel(ax, pk, pick, title):
    for v, (col, ls, lw) in ST.items():
        for key, r in D.get(pk, {}).get(v, {}).items():
            if not pick(key): continue
            c = r['curve']; ax.plot([t[1] for t in c], [t[2] for t in c], ls, color=col, lw=lw, label=f"{v} (dips {r['dips']}, lasting .68 {r['last68']:.0f} m)" if r['last68'] else f"{v} (dips {r['dips']}, peak {r['peak']:.2f})")
            ps = [t for t in c if t[3] == 'person']
            if ps: ax.plot([ps[0][1]], [ps[0][2]], 'v', color=col, ms=6)
    for y in (0.3, 0.5, 0.68): ax.axhline(y, color='grey', lw=0.4)
    ax.invert_xaxis(); ax.set_xlabel('reported range (m)'); ax.set_ylabel('confidence'); ax.set_title(title, fontsize=9); ax.legend(fontsize=6, loc='lower right')
P = [('ride', 'r3|', 'ride near worker r3 (triangle = first "person")'), ('ride', 'r1|', 'ride far worker r1'), ('ride', 'r0|', 'ride tripod r0'),
     ('ride', 'r2|', 'ride r2: empty switch 2 echo (lower is better)'), ('x_rg46_A', None, 'external 46: lying person'), ('x_rg11_A', None, 'external 11: box on the track')]
fig, axs = plt.subplots(2, 3, figsize=(18, 10))
for ax, (pk, pre, t) in zip(axs.flat, P):
    if pre is None:
        want = 'person' if '46' in pk else 'box'
        keys = [k for v in D.get(pk, {}).values() for k in v if want in k.split('|')[1]]
        pre = (keys[0].split('|')[0] + '|') if keys else 'none'
    panel(ax, pk, lambda k, pre=pre: k.startswith(pre), t)
fig.suptitle('v38f (dotted grey, mostly hidden under v38s) / v38g hard foot (thin purple) / v38s smoother only (dashed blue) / v38h smoother + soft foot sharing (red); grey lines 0.30 / 0.50 / 0.68', fontsize=11)
fig.tight_layout(); fig.savefig(sys.argv[2], dpi=80, pil_kwargs=dict(quality=85))
