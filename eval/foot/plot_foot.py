"""f_foot.jpg: python plot_foot.py cmp_ride.json cmp_11.json flog_ride.jsonl frames_dir out.jpg  (cmp json: {pk: {version: {key: {curve: [[k, range, conf, class]]}}}})"""
import json, sys, os, glob
import numpy as np, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt, cv2
CR, C11, FL, FR, OUT = sys.argv[1:6]
R = json.load(open(CR)); X = json.load(open(C11))
WC = {'object': '#888888', 'object at switch': '#e08a00', 'switch (nothing seen)': '#1f77b4', 'object on switch': '#9467bd', 'person': '#d62728', 'tripod': '#2ca02c'}
fig = plt.figure(figsize=(18, 11)); gs = fig.add_gridspec(2, 3)
def curves(ax, D, pick, title):
    for v, ls in (('v38f', ':'), ('v38g', '-'), ('v38g2', '--')):
        for key, r in D.get(v, {}).items():
            if not pick(key): continue
            c = r['curve']; rr = [t[1] for t in c]; cc = [t[2] for t in c]
            ax.plot(rr, cc, ls, color='k', lw=0.6, alpha=0.5)
            for w in dict.fromkeys(t[3] for t in c):
                m = [t for t in c if t[3] == w]; ax.scatter([t[1] for t in m], [t[2] for t in m], s=6 if v != 'v38f' else 3, color=WC.get(w, 'c'), marker='o' if v == 'v38g' else 'x' if v == 'v38g2' else '.', label=f'{v} {w}')
    for v, y0 in (('v38f', 0.27), ('v38g', 0.24), ('v38g2', 0.21)):                       # word strips: one bar per version, coloured by the word at each range
        for key, r in D.get(v, {}).items():
            if not pick(key): continue
            c = r['curve']; ax.scatter([t[1] for t in c], [y0 - (0.006 if key.startswith('r3') else 0)] * len(c), s=4, marker='s', color=[WC.get(t[3], 'c') for t in c])
        ax.text(ax.get_xlim()[0] if False else 0, y0, ' ' + v, fontsize=6, va='center')
    for y in (0.3, 0.5, 0.68): ax.axhline(y, color='grey', lw=0.4)
    ax.set_ylim(0.18, None); ax.invert_xaxis(); ax.set_xlabel('reported range (m)'); ax.set_ylabel('confidence'); ax.set_title(title, fontsize=9)
    h, l = ax.get_legend_handles_labels(); u = dict(zip(l, h)); ax.legend(u.values(), u.keys(), fontsize=6, loc='lower left')
curves(fig.add_subplot(gs[0, 0]), R['ride'], lambda k: k.startswith('r2|'), 'ride r2 (empty switch 2): ... v38f, o v38g, x v38g2; colour = word')
curves(fig.add_subplot(gs[0, 1]), R['ride'], lambda k: k.startswith('r1|') or k.startswith('r3|'), 'ride workers r1 / r3')
curves(fig.add_subplot(gs[0, 2]), X['x_rg11_A'], lambda k: k.startswith('r0|'), 'recording 11 branch echo (real thing): word cost')
L = [json.loads(l) for l in open(FL)]
ax = fig.add_subplot(gs[1, 0])
for tid, col, nm in ((2, '#1f77b4', 'r2 (empty switch)'), (1, '#d62728', 'r1 far worker'), (3, '#ff7f0e', 'r3 near worker')):
    pts = [(x['z'], h[1] - x['z'], h[2], h[3]) for x in L if x['tid'] == tid for h in x['hits'] if h[0] == 'body' and h[4] >= 0.05]
    if pts: a = np.array(pts); ax.scatter(a[:, 0], a[:, 1], s=8, color=col, alpha=0.6, label=nm)
zz = np.linspace(30, 900, 200); sg = np.maximum(5, zz * zz / 10572 * 2); ax.plot(zz, sg, 'k--', lw=0.8, label='+-sigma'); ax.plot(zz, -sg, 'k--', lw=0.8)
ax.axhspan(50, 75, color='#d62728', alpha=0.08); ax.set_ylim(-200, 200); ax.invert_xaxis(); ax.set_xlabel('echo range (m)'); ax.set_ylabel('Z_foot - echo range (m)')
ax.set_title('ride: far-crop/segmenter bodies offered to each echo (share >= 0.05)\nshaded: workers 50-75 m beyond switch 2', fontsize=9); ax.legend(fontsize=7)
ax = fig.add_subplot(gs[1, 1])
pts = [(x['z'], h[2], h[3]) for x in L if x['tid'] == 2 for h in x['hits'] if h[0] == 'body' and h[4] >= 0.05]
if pts: a = np.array(pts); ax.scatter(a[:, 0], a[:, 1], s=8, label='w (foot match)'); ax.scatter(a[:, 0], a[:, 2], s=8, marker='x', label='w after best-echo assignment')
ax.axhline(0.5, color='grey', lw=0.5); ax.invert_xaxis(); ax.set_xlabel('r2 echo range (m)'); ax.set_ylabel('weight'); ax.set_title('r2: weights of the bodies it collected', fontsize=9); ax.legend(fontsize=7)
ax = fig.add_subplot(gs[1, 2])
cand = [x for x in L if x['tid'] == 2 and 380 <= x['z'] <= 470 and any(h[0] == 'body' and h[4] >= 0.05 for h in x['hits'])]
if cand:
    x = cand[len(cand) // 2]; fn = glob.glob(os.path.join(FR, '%04d_*.jpg' % x['i']))[0]; im = cv2.imread(fn)
    same = [y for y in L if y['k'] == x['k']]; VH, FF = 355.3, 10994.0
    r0, r1_, c0, c1 = 368, 392, 620, 730; crop = cv2.resize(im[r0:r1_, c0:c1], None, fx=8, fy=8, interpolation=cv2.INTER_NEAREST)
    ax.imshow(crop[:, :, ::-1]); cols = {0: 'g', 1: 'r', 2: 'b', 3: 'orange'}
    for y in same:
        v = VH + FF / y['z']; ax.axhline((v - r0) * 8, color=cols.get(y['tid'], 'w'), lw=1, ls='--'); ax.text(5 + 220 * (y['tid'] % 4), (v - r0) * 8 - 3, f"echo r{y['tid']} {y['z']:.0f} m", color=cols.get(y['tid'], 'w'), fontsize=7)
    for h in x['hits']:
        if h[0] != 'body': continue
        v = VH + FF / h[1]; ax.axhline((v - r0) * 8, color='yellow', lw=1.5); ax.text(crop.shape[1] - 330, (v - r0) * 8 + 10, f'foot {h[1]:.0f} m w={h[2]:.2f}', color='yellow', fontsize=7)
    ax.set_title(f"ride picture {x['i']}: echo rows (dashed, nominal v_h 355.3, no drift) vs body foot rows (yellow)", fontsize=8); ax.axis('off')
fig.tight_layout(); fig.savefig(OUT, dpi=80); print('wrote', OUT)
